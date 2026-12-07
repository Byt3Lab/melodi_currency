import json
import os
import unittest
from contextlib import asynccontextmanager
from unittest.mock import MagicMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from core.module.module_manager import ModuleManager
from modules.melodi_currency.config import CurrencyTables, MODULE_NAME, PREFIX_TABLE
from modules.melodi_currency.models import CurrencyModel, ExchangeRateModel
from modules.melodi_currency.module import CurrencyModule
from modules.melodi_currency.services import (
    CurrencyNotFoundError,
    CurrencyService,
    CurrencyValidationError,
    CurrencyVetoError,
)


class _InMemoryDB:
    def __init__(self) -> None:
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def create_tables(self) -> None:
        tables = [CurrencyModel.__table__, ExchangeRateModel.__table__]
        async with self.engine.begin() as conn:
            await conn.run_sync(lambda sc: CurrencyModel.metadata.create_all(sc, tables=tables))

    @asynccontextmanager
    async def get_session(self):
        async with self.session_factory() as session:
            yield session

    async def close(self) -> None:
        await self.engine.dispose()


class TestMelodiCurrencyModule(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = _InMemoryDB()
        await self.db.create_tables()
        self.filters: dict[str, list] = {}
        self.events: list[tuple[str, dict]] = []

        self.app = MagicMock()
        self.app.db = self.db
        self.app.server = MagicMock()
        self.app.server.app = MagicMock()
        self.app.server.app.debug = False
        self.app.event_bus = None

        self.mod = CurrencyModule()
        self.mod.app = self.app
        self.mod.dirname = MODULE_NAME
        self.mod.t = lambda key, default=None, context=None: default or key

        async def _exec_filter(hook_name, payload=None):
            current = payload
            for fn in self.filters.get(hook_name, []):
                current = await fn(current)
            return current

        async def _notify_event(event_name, data=None):
            self.events.append((event_name, data))

        self.mod.execute_filter = _exec_filter
        self.mod.notify_event_listener = _notify_event
        self.service = CurrencyService(self.mod)
        self.mod.currency_service = self.service

    async def asyncTearDown(self):
        await self.db.close()

    def test_01_naming_prefix_and_standalone_manifest(self):
        mm = ModuleManager.__new__(ModuleManager)
        self.assertTrue(mm.is_valid_module_name("melodi_currency"))
        self.assertIn("melodi_currency", PREFIX_TABLE)
        self.assertTrue(CurrencyTables.CURRENCIES.startswith(PREFIX_TABLE))
        with open("modules/melodi_currency/infos.json", encoding="utf-8") as fh:
            info = json.load(fh)
        self.assertEqual(info["depends"], ["base"])

    async def test_02_module_load_rbac_nav_and_i18n(self):
        mod = CurrencyModule()
        mod.app = self.app
        mod.api_router = MagicMock()
        mod.api_admin_router = MagicMock()
        mod.admin_router = MagicMock()
        mod.add_action = MagicMock()
        mod.register_navigation = MagicMock()
        await mod.load()

        nav_kwargs = mod.register_navigation.call_args.kwargs
        self.assertEqual(nav_kwargs["required_permission"], "melodi_currency.currency:read")
        for child in nav_kwargs["children"]:
            self.assertEqual(child["required_permission"], "melodi_currency.currency:read")

        for lang in ("fr", "en"):
            path = os.path.join("modules", "melodi_currency", "langs", lang, "messages.json")
            self.assertTrue(os.path.exists(path))

    async def test_03_crud_source_traceability_and_conversions(self):
        await self.service.seed_defaults()

        # Enregistrement d'un taux par un module métier tiers (traçabilité source_module)
        rate = await self.service.save_rate(
            {
                "from_currency": "USD",
                "to_currency": "XAF",
                "rate": "610.50",
                "source_module": "byt3lab_asso",
                "source_reference": "TARIF-2026",
            }
        )
        self.assertEqual(rate["source_module"], "byt3lab_asso")
        self.assertEqual(rate["source_reference"], "TARIF-2026")

        # Filtre par source_module
        by_asso = await self.service.list_rates(source_module="byt3lab_asso")
        self.assertEqual(by_asso["total"], 1)

        # Conversion directe EUR -> XAF
        direct = await self.service.convert_amount(100, "EUR", "XAF")
        self.assertEqual(direct["method"], "direct")
        self.assertEqual(direct["converted_amount"], 65596.0)

        # Conversion inverse XAF -> EUR
        inv = await self.service.convert_amount(655957, "XAF", "EUR")
        self.assertEqual(inv["method"], "inverse")
        self.assertAlmostEqual(inv["converted_amount"], 1000.0, places=2)

        # Conversion triangulée USD -> EUR via devise de base XAF
        tri = await self.service.convert_amount(100, "USD", "EUR")
        self.assertEqual(tri["method"], "triangulated:XAF")
        self.assertGreater(tri["converted_amount"], 80.0)

        # Validation
        with self.assertRaises(CurrencyValidationError):
            await self.service.save_currency({"code": "1", "name": "Bad"})

    async def test_04_before_delete_virtual_fk_veto_and_base_protection(self):
        await self.service.seed_defaults()

        # Impossible de supprimer la devise de base
        with self.assertRaises(CurrencyVetoError):
            await self.service.delete_currency("XAF")

        # Veto par un module tiers (ex: melodi_invoicing)
        async def veto_eur(payload):
            if payload["entity_id"] == "EUR":
                payload["allowed"] = False
                payload["reason"] = "Devise utilisée par melodi_invoicing"
            return payload

        self.filters["currency.before_delete"] = [veto_eur]
        with self.assertRaises(CurrencyVetoError):
            await self.service.delete_currency("EUR")

        # Sans veto, la suppression fonctionne
        self.filters.clear()
        res = await self.service.delete_currency("CAD")
        self.assertTrue(res["deleted"])
        with self.assertRaises(CurrencyNotFoundError):
            await self.service.get_currency("CAD")


if __name__ == "__main__":
    unittest.main()

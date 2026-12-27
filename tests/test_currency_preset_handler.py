"""Tests unitaires du handler de preset `currency.list` dans `melodi_currency`."""

from __future__ import annotations

import unittest
from contextlib import asynccontextmanager
from types import SimpleNamespace

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from modules.melodi_currency.models.currency_model import CurrencyModel
from modules.melodi_currency.services.currency_preset_handler import CurrencyPresetHandler


class _DB:
    def __init__(self, sf) -> None:
        self._sf = sf

    @asynccontextmanager
    async def get_session(self):
        async with self._sf() as session:
            yield session

    @asynccontextmanager
    async def get_read_session(self):
        async with self._sf() as session:
            yield session


class TestCurrencyPresetHandler(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with self.engine.begin() as conn:
            await conn.run_sync(CurrencyModel.__table__.create)
        sf = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.handler = CurrencyPresetHandler(SimpleNamespace(db=_DB(sf)))

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def test_insert_only_merge_and_export(self):
        records = [
            {"code": "XAF", "name": "Franc CFA", "symbol": "FCFA", "decimal_places": 0, "symbol_position": "after"},
            {"code": "EUR", "name": "Euro", "symbol": "€", "decimal_places": 2, "symbol_position": "after"},
        ]
        res1 = await self.handler.apply(records, strategy="insert_only", context={"preset_slug": "cemac", "version": "1.0.0"})
        self.assertTrue(res1.success)
        self.assertEqual(res1.inserted, 2)

        # insert_only ignore les existants même si le nom change
        records_mod = [{"code": "XAF", "name": "Franc CFA BEAC", "symbol": "FCFA", "decimal_places": 0, "symbol_position": "after"}]
        res2 = await self.handler.apply(records_mod, strategy="insert_only", context={"preset_slug": "cemac", "version": "1.1.0"})
        self.assertEqual(res2.skipped, 1)
        self.assertEqual(res2.updated, 0)

        # merge met à jour l'entrée existante
        res3 = await self.handler.apply(records_mod, strategy="merge", context={"preset_slug": "cemac", "version": "1.1.0"})
        self.assertEqual(res3.updated, 1)

        exported = await self.handler.export_data()
        self.assertEqual(len(exported), 2)
        xaf = next(r for r in exported if r["code"] == "XAF")
        self.assertEqual(xaf["name"], "Franc CFA BEAC")


if __name__ == "__main__":
    unittest.main()

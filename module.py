from __future__ import annotations

from typing import Any

from core.module import ApplicationModule, Perm
from core.utils.url import _url
from modules.melodi_currency.components import currency_filter_comp
from modules.melodi_currency.controllers.api import CurrencyAPIController
from modules.melodi_currency.controllers.web import CurrencyWebController
from modules.melodi_currency.services import CurrencyService


class CurrencyModule(ApplicationModule):
    """Module de base autonome de gestion des devises et taux de change."""

    def __init__(self) -> None:
        super().__init__(name="melodi_currency", router_name="melodi_currency")
        self.currency_service: CurrencyService | None = None

    permissions = [
        Perm("currency:read", description="Consulter les devises, taux de change et convertir des montants"),
        Perm("currency:write", description="Créer, modifier et supprimer les devises et taux de change"),
    ]

    async def run_dev_migrations(self) -> None:
        from modules.melodi_currency.models import CurrencyModel, ExchangeRateModel

        await self.app.db.create_all([CurrencyModel, ExchangeRateModel])

    def _register_actions(self) -> None:
        self.add_action("currency.list", self.action_list_currencies)
        self.add_action("currency.get", self.action_get_currency)
        self.add_action("currency.rates.list", self.action_list_rates)
        self.add_action("currency.rate.upsert", self.action_upsert_rate)
        self.add_action("currency.convert", self.action_convert_amount)
        self.add_action("currency.format", self.action_format_amount)
        self.add_action("currency.seed", self.action_seed)
        # Alias rétrocompatibles
        self.add_action("get_currencies_and_rates", self.action_get_currencies_and_rates)
        self.add_action("convert_amount", self.action_convert_amount)

    def _register_routes(self) -> None:
        for router in (self.api_router, self.api_admin_router):
            router.add_route("/stats", CurrencyAPIController.stats, methods=["GET"])
            router.add_route("/currencies", CurrencyAPIController.list_currencies, methods=["GET"])
            router.add_route("/currencies", CurrencyAPIController.save_currency, methods=["POST"])
            router.add_route("/currencies/<code>", CurrencyAPIController.get_currency, methods=["GET"])
            router.add_route("/currencies/<code>", CurrencyAPIController.save_currency, methods=["PUT"])
            router.add_route("/currencies/<code>", CurrencyAPIController.delete_currency, methods=["DELETE"])

            router.add_route("/rates", CurrencyAPIController.list_rates, methods=["GET"])
            router.add_route("/rates", CurrencyAPIController.save_rate, methods=["POST"])
            router.add_route("/rates/<rate_id>", CurrencyAPIController.delete_rate, methods=["DELETE"])

            router.add_route("/convert", CurrencyAPIController.convert, methods=["GET", "POST"])
            router.add_route("/seed", CurrencyAPIController.seed_defaults, methods=["POST"])

        self.admin_router.add_route("", CurrencyWebController.index, methods=["GET"])
        self.admin_router.add_route("/", CurrencyWebController.index, methods=["GET"])

    def _register_navigation(self) -> None:
        perm_read = "melodi_currency.currency:read"
        self.register_navigation(
            id="melodi_currency_root",
            label="Devises",
            icon="name=currency_exchange&fill=white",
            url="/admin/melodi_currency/#/currencies",
            priority=32,
            required_permission=perm_read,
            children=[
                {
                    "id": "melodi_currency_list",
                    "label": "Devises",
                    "icon": "name=payments&fill=white",
                    "url": "/admin/melodi_currency/#/currencies",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_currency_rates",
                    "label": "Taux de change",
                    "icon": "name=trending_up&fill=white",
                    "url": "/admin/melodi_currency/#/rates",
                    "required_permission": perm_read,
                },
                {
                    "id": "melodi_currency_converter",
                    "label": "Convertisseur",
                    "icon": "name=calculate&fill=white",
                    "url": "/admin/melodi_currency/#/converter",
                    "required_permission": perm_read,
                },
            ],
        )

    def _register_components(self) -> None:
        if getattr(self, "app", None) and getattr(self.app, "component_registry", None):
            self.register_many_components({
                "currency_filter": currency_filter_comp,
                "currency_filter_comp": currency_filter_comp,
            })

    def _register_assets(self) -> None:
        def _resolve_url(context: dict[str, Any]) -> str:
            opts: dict[str, Any] = {"module": "melodi_currency", "path": ["components", "index.js"]}
            if context.get("app_version"):
                opts["v"] = context["app_version"]
            return _url("static", opts)

        self.enqueue_script(
            "melodi-currency-components",
            _resolve_url,
            scope="all",
            priority=20,
            deps=("base-components-index",),
            location="body",
            type="module",
        )

    async def load(self) -> None:
        self.currency_service = CurrencyService(self)

        if getattr(getattr(self.app, "server", None), "app", None) and self.app.server.app.debug:
            await self.run_dev_migrations()

        self._register_actions()
        self._register_routes()
        self._register_navigation()
        self._register_components()
        self._register_assets()

        # Enregistrement du handler de preset `currency.list`
        registry = getattr(self.app, "preset_registry", None)
        if registry is not None:
            from modules.melodi_currency.services.currency_preset_handler import CurrencyPresetHandler
            registry.register(CurrencyPresetHandler(self.app))

    # ─── Handlers d'Actions Inter-Modules ──────────────────────────────────────

    async def action_list_currencies(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.currency_service is not None
        return await self.currency_service.list_currencies(
            search=p.get("search"),
            active_only=bool(p.get("active_only", False)),
            source_module=p.get("source_module"),
            codes=p.get("codes"),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_get_currency(self, payload: dict[str, Any] | None = None) -> dict[str, Any] | None:
        p = payload or {}
        assert self.currency_service is not None
        code = p.get("code") or p.get("id")
        if not code:
            return None
        try:
            return await self.currency_service.get_currency(str(code))
        except Exception:
            return None

    async def action_list_rates(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        p = payload or {}
        assert self.currency_service is not None
        return await self.currency_service.list_rates(
            from_currency=p.get("from_currency"),
            to_currency=p.get("to_currency"),
            source_module=p.get("source_module"),
            active_only=bool(p.get("active_only", False)),
            limit=p.get("limit"),
            offset=p.get("offset"),
        )

    async def action_upsert_rate(self, payload: dict[str, Any]) -> dict[str, Any]:
        assert self.currency_service is not None
        return await self.currency_service.save_rate(payload or {})

    async def action_convert_amount(self, payload: dict[str, Any]) -> dict[str, Any]:
        p = payload or {}
        assert self.currency_service is not None
        return await self.currency_service.convert_amount(
            p.get("amount", 0),
            str(p.get("from_currency") or ""),
            str(p.get("to_currency") or ""),
        )

    async def action_format_amount(self, payload: dict[str, Any]) -> str:
        p = payload or {}
        assert self.currency_service is not None
        return await self.currency_service.format_amount(
            p.get("amount", 0),
            str(p.get("currency_code") or ""),
        )

    async def action_get_currencies_and_rates(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self.currency_service is not None
        currs = await self.currency_service.list_currencies(active_only=True, limit=300)
        rates = await self.currency_service.list_rates(active_only=True, limit=500)
        return {"currencies": currs["items"], "rates": rates["items"]}

    async def action_seed(self, payload: dict[str, Any] | None = None) -> dict[str, int]:
        assert self.currency_service is not None
        return await self.currency_service.seed_defaults()


module = CurrencyModule()

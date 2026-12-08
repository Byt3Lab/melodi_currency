from __future__ import annotations

from typing import Any

from core.routing import Request, Response
from core.routing.decorator import require_permission
from modules.melodi_currency.config import CurrencyConfig
from modules.melodi_currency.services.currency_service import CurrencyError, CurrencyService


class CurrencyAPIController:
    """Contrôleur API REST JSON autonome pour `melodi_currency`."""

    @staticmethod
    def _get_service(request: Request) -> CurrencyService:
        module = getattr(request, "module", None) or request.app.module_manager.modules.get("melodi_currency")
        if module and getattr(module, "currency_service", None):
            return module.currency_service
        return CurrencyService(module)

    @staticmethod
    async def _read_json(request: Request) -> dict[str, Any]:
        if hasattr(request, "get_json"):
            data = request.get_json()
            if hasattr(data, "__await__"):
                data = await data
            return data if isinstance(data, dict) else {}
        data = getattr(request, "json", None)
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _query(request: Request) -> dict[str, Any]:
        return getattr(request, "args", None) or getattr(request, "query", None) or {}

    @staticmethod
    def _parse_pagination(q: dict[str, Any]) -> tuple[int, int]:
        try:
            limit = int(q.get("limit", CurrencyConfig.DEFAULT_LIMIT))
        except (TypeError, ValueError):
            limit = CurrencyConfig.DEFAULT_LIMIT
        try:
            offset = int(q.get("offset", 0))
        except (TypeError, ValueError):
            offset = 0
        return limit, offset

    @staticmethod
    def _parse_bool(val: Any, default: bool = False) -> bool:
        if val is None:
            return default
        if isinstance(val, bool):
            return val
        return str(val).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _error_response(response: Response, exc: Exception):
        if isinstance(exc, CurrencyError):
            return response.render_json(
                {"success": False, "error": {"code": exc.code, "message": exc.message, "details": exc.details}},
                status_code=exc.status_code,
            )
        return response.render_json(
            {"success": False, "error": {"code": "INTERNAL_ERROR", "message": str(exc)}},
            status_code=500,
        )

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def stats(request: Request, response: Response):
        try:
            data = await CurrencyAPIController._get_service(request).get_stats()
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def list_currencies(request: Request, response: Response):
        try:
            q = CurrencyAPIController._query(request)
            limit, offset = CurrencyAPIController._parse_pagination(q)
            res = await CurrencyAPIController._get_service(request).list_currencies(
                search=q.get("search") or q.get("q") or None,
                active_only=CurrencyAPIController._parse_bool(q.get("active_only"), False),
                source_module=q.get("source_module") or None,
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def get_currency(request: Request, response: Response):
        try:
            code = request.params.get("code") or CurrencyAPIController._query(request).get("code")
            data = await CurrencyAPIController._get_service(request).get_currency(str(code or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:write")
    async def save_currency(request: Request, response: Response):
        try:
            body = await CurrencyAPIController._read_json(request)
            code_override = request.params.get("code")
            data = await CurrencyAPIController._get_service(request).save_currency(body, code_override=code_override)
            return response.render_json({"success": True, "data": data}, status_code=200 if code_override else 201)
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:write")
    async def delete_currency(request: Request, response: Response):
        try:
            q = CurrencyAPIController._query(request)
            code = request.params.get("code") or q.get("code")
            data = await CurrencyAPIController._get_service(request).delete_currency(str(code or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def list_rates(request: Request, response: Response):
        try:
            q = CurrencyAPIController._query(request)
            limit, offset = CurrencyAPIController._parse_pagination(q)
            res = await CurrencyAPIController._get_service(request).list_rates(
                from_currency=q.get("from_currency") or None,
                to_currency=q.get("to_currency") or None,
                source_module=q.get("source_module") or None,
                active_only=CurrencyAPIController._parse_bool(q.get("active_only"), False),
                limit=limit,
                offset=offset,
            )
            return response.render_json(
                {"success": True, "data": res["items"], "meta": {"total": res["total"], "limit": limit, "offset": offset}}
            )
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:write")
    async def save_rate(request: Request, response: Response):
        try:
            body = await CurrencyAPIController._read_json(request)
            data = await CurrencyAPIController._get_service(request).save_rate(body)
            return response.render_json({"success": True, "data": data}, status_code=201)
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:write")
    async def delete_rate(request: Request, response: Response):
        try:
            q = CurrencyAPIController._query(request)
            raw_id = request.params.get("rate_id") or q.get("rate_id") or q.get("id")
            if not raw_id:
                return response.render_json(
                    {"success": False, "error": {"code": "VALIDATION_FAILED", "message": "rate_id requis"}},
                    status_code=400,
                )
            data = await CurrencyAPIController._get_service(request).delete_rate(int(raw_id))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def convert(request: Request, response: Response):
        try:
            body = await CurrencyAPIController._read_json(request)
            q = CurrencyAPIController._query(request)
            amount = body.get("amount", q.get("amount"))
            from_c = body.get("from_currency", q.get("from_currency"))
            to_c = body.get("to_currency", q.get("to_currency"))
            data = await CurrencyAPIController._get_service(request).convert_amount(amount, str(from_c or ""), str(to_c or ""))
            return response.render_json({"success": True, "data": data})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

    @staticmethod
    @require_permission("melodi_currency.currency:write")
    async def seed_defaults(request: Request, response: Response):
        try:
            created = await CurrencyAPIController._get_service(request).seed_defaults()
            return response.render_json({"success": True, "data": created})
        except Exception as exc:
            return CurrencyAPIController._error_response(response, exc)

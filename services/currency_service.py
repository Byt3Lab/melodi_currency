"""
modules/melodi_currency/services/currency_service.py
====================================================
Service métier autonome de gestion des devises, taux de change et conversions.
- Calculs monétaires précis via `Decimal` (direct, inverse et triangulation via devise de base).
- Suppressions atomiques avec `currency.before_delete` et `rate.before_delete`.
- Traçabilité `source_module` visible dans les tables et l'UI.
"""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any

from modules.melodi_currency.config import CurrencyConfig
from modules.melodi_currency.repositories.currency_repository import CurrencyRepository


DEFAULT_CURRENCIES: list[dict[str, Any]] = [
    {"code": "XAF", "name": "Franc CFA (CEMAC)", "symbol": "FCFA", "decimal_places": 0, "symbol_position": "after", "is_base": True},
    {"code": "XOF", "name": "Franc CFA (UEMOA)", "symbol": "CFA", "decimal_places": 0, "symbol_position": "after", "is_base": False},
    {"code": "EUR", "name": "Euro", "symbol": "€", "decimal_places": 2, "symbol_position": "after", "is_base": False},
    {"code": "USD", "name": "Dollar américain", "symbol": "$", "decimal_places": 2, "symbol_position": "before", "is_base": False},
    {"code": "GBP", "name": "Livre sterling", "symbol": "£", "decimal_places": 2, "symbol_position": "before", "is_base": False},
    {"code": "CHF", "name": "Franc suisse", "symbol": "CHF", "decimal_places": 2, "symbol_position": "after", "is_base": False},
    {"code": "CAD", "name": "Dollar canadien", "symbol": "CA$", "decimal_places": 2, "symbol_position": "before", "is_base": False},
]

DEFAULT_RATES: list[dict[str, Any]] = [
    {"from_currency": "EUR", "to_currency": "XAF", "rate": Decimal("655.957000")},
    {"from_currency": "EUR", "to_currency": "XOF", "rate": Decimal("655.957000")},
    {"from_currency": "XAF", "to_currency": "XOF", "rate": Decimal("1.000000")},
    {"from_currency": "USD", "to_currency": "XAF", "rate": Decimal("605.000000")},
    {"from_currency": "GBP", "to_currency": "XAF", "rate": Decimal("765.000000")},
    {"from_currency": "CHF", "to_currency": "XAF", "rate": Decimal("685.000000")},
    {"from_currency": "CAD", "to_currency": "XAF", "rate": Decimal("440.000000")},
]


class CurrencyError(Exception):
    status_code = 400
    code = "CURRENCY_ERROR"

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None, details: dict | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details or {}


class CurrencyValidationError(CurrencyError):
    status_code = 400
    code = "VALIDATION_FAILED"


class CurrencyNotFoundError(CurrencyError):
    status_code = 404
    code = "NOT_FOUND"


class CurrencyVetoError(CurrencyError):
    status_code = 409
    code = "DELETE_RESTRICTED"


class CurrencyService:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.repo = CurrencyRepository(module)

    async def _emit_event(self, event_name: str, payload: dict[str, Any]) -> None:
        try:
            await self.module.notify_event_listener(event_name, payload)
        except Exception:
            pass
        event_bus = getattr(getattr(self.module, "app", None), "event_bus", None)
        if event_bus and hasattr(event_bus, "publish"):
            try:
                await event_bus.publish(self.module.dirname, event_name, payload)
            except Exception:
                pass

    async def _run_before_delete(self, hook_name: str, entity: Any, entity_id: Any, session: Any) -> None:
        payload = {
            "entity": entity,
            "entity_id": entity_id,
            "session": session,
            "allowed": True,
            "reason": None,
        }
        result = await self.module.execute_filter(hook_name, payload)
        if isinstance(result, dict) and result.get("allowed", True) is False:
            raise CurrencyVetoError(
                result.get("reason")
                or "Suppression refusée : cette devise est référencée par un autre module."
            )

    # ─── Stats ─────────────────────────────────────────────────────────────────

    async def get_stats(self) -> dict[str, Any]:
        return await self.repo.get_stats()

    # ─── Currencies ────────────────────────────────────────────────────────────

    async def list_currencies(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        source_module: str | None = None,
        codes: list[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_currencies(
            search=search,
            active_only=active_only,
            source_module=source_module,
            codes=codes,
            limit=limit,
            offset=offset,
        )
        return {"items": [c.to_dict() for c in items], "total": total}

    async def get_currency(self, code: str) -> dict[str, Any]:
        norm = str(code or "").strip().upper()
        if not norm:
            raise CurrencyValidationError("code requis")
        obj = await self.repo.get_currency(norm)
        if not obj:
            raise CurrencyNotFoundError(f"Devise introuvable : {norm}")
        return obj.to_dict()

    async def save_currency(self, payload: dict[str, Any], *, code_override: str | None = None) -> dict[str, Any]:
        code = str(code_override or payload.get("code") or payload.get("id") or "").strip().upper()
        if not re.match(r"^[A-Z]{3}$", code):
            raise CurrencyValidationError(
                "Le code devise doit contenir 3 lettres ISO 4217 (ex: XAF, EUR, USD).",
                details={"code": ["Code ISO 3 lettres requis"]},
            )

        name = str(payload.get("name") or "").strip()
        if not name:
            raise CurrencyValidationError("Le nom de la devise est requis.", details={"name": ["Champ requis"]})

        symbol = str(payload.get("symbol") or code).strip()
        try:
            decimal_places = int(payload.get("decimal_places", 2))
        except (TypeError, ValueError):
            raise CurrencyValidationError("decimal_places doit être un entier entre 0 et 6.")
        if decimal_places < 0 or decimal_places > 6:
            raise CurrencyValidationError("decimal_places doit être compris entre 0 et 6.")

        symbol_position = str(payload.get("symbol_position") or "after").strip().lower()
        if symbol_position not in {"before", "after"}:
            symbol_position = "after"

        is_base = bool(payload.get("is_base", False))
        is_active = bool(payload.get("is_active", True))
        source_module = str(payload.get("source_module") or CurrencyConfig.DEFAULT_SOURCE_MODULE).strip()
        source_reference = str(payload.get("source_reference") or "").strip() or None

        data = {
            "name": name,
            "symbol": symbol,
            "decimal_places": decimal_places,
            "symbol_position": symbol_position,
            "is_base": is_base,
            "is_active": is_active,
            "source_module": source_module,
            "source_reference": source_reference,
        }

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                if is_base:
                    await self.repo.clear_base_flag(session)
                existing = await self.repo.get_currency(code, session=session)
                if existing:
                    saved = await self.repo.update_currency(code, data, session=session)
                    event_name = "currency.updated"
                else:
                    saved = await self.repo.create_currency({"code": code, **data}, session=session)
                    event_name = "currency.created"
                result = saved.to_dict()

        await self._emit_event(event_name, result)
        return result

    async def delete_currency(self, code: str) -> dict[str, Any]:
        norm = str(code or "").strip().upper()
        if not norm:
            raise CurrencyValidationError("code requis")

        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_currency(norm, session=session)
                if not entity:
                    raise CurrencyNotFoundError(f"Devise introuvable : {norm}")
                if entity.is_base:
                    raise CurrencyVetoError("Impossible de supprimer la devise de base active.")
                await self._run_before_delete("currency.before_delete", entity, norm, session)
                await self.repo.delete_currency(norm, session=session)

        await self._emit_event("currency.deleted", {"code": norm, "id": norm})
        return {"id": norm, "code": norm, "deleted": True}

    # ─── Exchange Rates ────────────────────────────────────────────────────────

    async def list_rates(
        self,
        *,
        from_currency: str | None = None,
        to_currency: str | None = None,
        source_module: str | None = None,
        active_only: bool = False,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict[str, Any]:
        items, total = await self.repo.list_rates(
            from_currency=from_currency,
            to_currency=to_currency,
            source_module=source_module,
            active_only=active_only,
            limit=limit,
            offset=offset,
        )
        return {"items": [r.to_dict() for r in items], "total": total}

    async def save_rate(self, payload: dict[str, Any]) -> dict[str, Any]:
        from_curr = str(payload.get("from_currency") or "").strip().upper()
        to_curr = str(payload.get("to_currency") or "").strip().upper()
        if not re.match(r"^[A-Z]{3}$", from_curr) or not re.match(r"^[A-Z]{3}$", to_curr):
            raise CurrencyValidationError("from_currency et to_currency doivent être des codes ISO 3 lettres.")
        if from_curr == to_curr:
            raise CurrencyValidationError("Les devises source et cible doivent être différentes.")

        try:
            rate = Decimal(str(payload.get("rate")))
        except (InvalidOperation, TypeError, ValueError):
            raise CurrencyValidationError("rate doit être un nombre décimal valide.")
        if rate <= 0:
            raise CurrencyValidationError("rate doit être strictement supérieur à 0.")

        if not await self.repo.get_currency(from_curr):
            raise CurrencyNotFoundError(f"Devise source introuvable : {from_curr}")
        if not await self.repo.get_currency(to_curr):
            raise CurrencyNotFoundError(f"Devise cible introuvable : {to_curr}")

        source_module = str(payload.get("source_module") or CurrencyConfig.DEFAULT_SOURCE_MODULE).strip()
        source_reference = str(payload.get("source_reference") or "").strip() or None
        is_active = bool(payload.get("is_active", True))

        saved = await self.repo.upsert_rate(
            {
                "from_currency": from_curr,
                "to_currency": to_curr,
                "rate": rate.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP),
                "is_active": is_active,
                "source_module": source_module,
                "source_reference": source_reference,
            }
        )
        result = saved.to_dict()
        await self._emit_event("rate.updated", result)
        return result

    async def delete_rate(self, rate_id: int) -> dict[str, Any]:
        rid = int(rate_id)
        async with self.module.app.db.get_session() as session:
            async with session.begin():
                entity = await self.repo.get_rate_by_id(rid, session=session)
                if not entity:
                    raise CurrencyNotFoundError(f"Taux introuvable : {rid}")
                await self._run_before_delete("rate.before_delete", entity, rid, session)
                await self.repo.delete_rate(rid, session=session)
        await self._emit_event("rate.deleted", {"id": rid})
        return {"id": rid, "deleted": True}

    # ─── Conversion & Formatting ───────────────────────────────────────────────

    async def _resolve_rate(self, from_curr: str, to_curr: str) -> tuple[Decimal, str]:
        if from_curr == to_curr:
            return Decimal("1"), "identity"

        # 1. Taux direct
        direct = await self.repo.get_rate_pair(from_curr, to_curr)
        if direct and direct.is_active:
            return Decimal(str(direct.rate)), "direct"

        # 2. Taux inverse (1 / rate)
        inverse = await self.repo.get_rate_pair(to_curr, from_curr)
        if inverse and inverse.is_active and Decimal(str(inverse.rate)) > 0:
            return (Decimal("1") / Decimal(str(inverse.rate))), "inverse"

        # 3. Triangulation via la devise de base (from -> base -> to)
        base = await self.repo.get_base_currency()
        if base and base.code not in {from_curr, to_curr}:
            r1 = await self._direct_or_inverse(from_curr, base.code)
            r2 = await self._direct_or_inverse(base.code, to_curr)
            if r1 is not None and r2 is not None:
                return r1 * r2, f"triangulated:{base.code}"

        raise CurrencyNotFoundError(f"Aucun taux de change disponible entre {from_curr} et {to_curr}.")

    async def _direct_or_inverse(self, a: str, b: str) -> Decimal | None:
        direct = await self.repo.get_rate_pair(a, b)
        if direct and direct.is_active:
            return Decimal(str(direct.rate))
        inverse = await self.repo.get_rate_pair(b, a)
        if inverse and inverse.is_active and Decimal(str(inverse.rate)) > 0:
            return Decimal("1") / Decimal(str(inverse.rate))
        return None

    async def convert_amount(
        self, amount: float | str | Decimal, from_currency: str, to_currency: str
    ) -> dict[str, Any]:
        try:
            dec_amount = Decimal(str(amount))
        except (InvalidOperation, TypeError, ValueError):
            raise CurrencyValidationError("amount doit être un nombre valide.")

        f_curr = str(from_currency or "").strip().upper()
        t_curr = str(to_currency or "").strip().upper()
        if not f_curr or not t_curr:
            raise CurrencyValidationError("from_currency et to_currency sont requis.")

        rate, method = await self._resolve_rate(f_curr, t_curr)
        target_curr = await self.repo.get_currency(t_curr)
        decimals = target_curr.decimal_places if target_curr else 2
        quant = Decimal("1") if decimals == 0 else Decimal(f"1e-{decimals}")
        converted = (dec_amount * rate).quantize(quant, rounding=ROUND_HALF_UP)

        return {
            "amount": float(dec_amount),
            "from_currency": f_curr,
            "to_currency": t_curr,
            "rate": float(rate.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)),
            "converted_amount": float(converted),
            "converted_str": str(converted),
            "decimal_places": decimals,
            "method": method,
        }

    async def format_amount(self, amount: float | str | Decimal, currency_code: str) -> str:
        dec_amount = Decimal(str(amount))
        curr = await self.repo.get_currency(str(currency_code or "").strip().upper())
        decimals = curr.decimal_places if curr else 2
        symbol = curr.symbol if curr else str(currency_code).upper()
        pos = curr.symbol_position if curr else "after"
        quant = Decimal("1") if decimals == 0 else Decimal(f"1e-{decimals}")
        rounded = dec_amount.quantize(quant, rounding=ROUND_HALF_UP)
        formatted_num = f"{rounded:,.{decimals}f}".replace(",", " ")
        return f"{symbol} {formatted_num}" if pos == "before" else f"{formatted_num} {symbol}"

    # ─── Seeder idempotent ─────────────────────────────────────────────────────

    async def seed_defaults(self) -> dict[str, int]:
        created = {"currencies": 0, "rates": 0}
        has_base = await self.repo.get_base_currency() is not None
        for item in DEFAULT_CURRENCIES:
            if not await self.repo.get_currency(item["code"]):
                row = dict(item)
                if has_base:
                    row["is_base"] = False
                await self.repo.create_currency(row)
                created["currencies"] += 1

        for item in DEFAULT_RATES:
            if not await self.repo.get_rate_pair(item["from_currency"], item["to_currency"]):
                await self.repo.upsert_rate(
                    {
                        **item,
                        "source_module": CurrencyConfig.DEFAULT_SOURCE_MODULE,
                        "source_reference": "seed_defaults",
                        "is_active": True,
                    }
                )
                created["rates"] += 1
        return created

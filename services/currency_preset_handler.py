"""Handler de preset pour `melodi_currency` (`currency.list`)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select

from base.services.preset_handler_registry import BasePresetHandler, PresetApplyResult
from modules.melodi_currency.models.currency_model import CurrencyModel


class CurrencyPresetHandler(BasePresetHandler):
    """Importe et exporte la liste des devises ISO 4217 dans `melodi_currency`."""

    preset_type = "currency.list"
    target_module = "melodi_currency"
    schema_version = "1"
    label = "Liste des devises (ISO 4217)"
    description = "Importe ou exporte les devises monétaires (code, nom, symbole, décimales)."
    natural_key = ("code",)
    supported_strategies = ("insert_only", "merge")
    json_schema = {
        "required": ["code", "name", "symbol"],
        "natural_key": ["code"],
        "properties": {
            "code": {"type": "string", "minLength": 3, "maxLength": 3},
            "name": {"type": "string", "minLength": 1, "maxLength": 80},
            "symbol": {"type": "string", "minLength": 1, "maxLength": 12},
            "decimal_places": {"type": "integer", "minimum": 0, "maximum": 6},
            "symbol_position": {"type": "string", "enum": ["before", "after"]},
            "is_base": {"type": "boolean"},
            "is_active": {"type": "boolean"},
        },
    }

    async def export_data(self, options: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        async with self.app.db.get_read_session() as session:
            rows = list((await session.execute(select(CurrencyModel).order_by(CurrencyModel.code.asc()))).scalars().all())
        return [
            {
                "code": r.code,
                "name": r.name,
                "symbol": r.symbol,
                "decimal_places": int(r.decimal_places),
                "symbol_position": r.symbol_position,
                "is_base": bool(r.is_base),
                "is_active": bool(r.is_active),
            }
            for r in rows
        ]

    async def apply(
        self,
        records: list[dict[str, Any]],
        strategy: str,
        context: dict[str, Any],
    ) -> PresetApplyResult:
        inserted = 0
        updated = 0
        skipped = 0
        source_ref = f"{context.get('preset_slug', 'preset')}@{context.get('version', '1.0.0')}"

        async with self.app.db.get_session() as session:
            for rec in records:
                code = str(rec.get("code") or "").strip().upper()
                if len(code) != 3:
                    skipped += 1
                    continue
                existing = await session.get(CurrencyModel, code)
                name = str(rec.get("name") or code).strip()[:80]
                symbol = str(rec.get("symbol") or code).strip()[:12]
                decimals = int(rec.get("decimal_places", 2))
                pos = str(rec.get("symbol_position") or "after").strip().lower()
                if pos not in ("before", "after"):
                    pos = "after"
                is_active = bool(rec.get("is_active", True))

                if existing is not None:
                    if strategy == "insert_only":
                        skipped += 1
                        continue
                    changed = (
                        existing.name != name
                        or existing.symbol != symbol
                        or int(existing.decimal_places) != decimals
                        or existing.symbol_position != pos
                        or bool(existing.is_active) != is_active
                    )
                    if changed:
                        existing.name = name
                        existing.symbol = symbol
                        existing.decimal_places = decimals
                        existing.symbol_position = pos
                        existing.is_active = is_active
                        existing.source_module = "preset"
                        existing.source_reference = source_ref
                        updated += 1
                    else:
                        skipped += 1
                else:
                    session.add(
                        CurrencyModel(
                            code=code,
                            name=name,
                            symbol=symbol,
                            decimal_places=decimals,
                            symbol_position=pos,
                            is_base=bool(rec.get("is_base", False)),
                            is_active=is_active,
                            source_module="preset",
                            source_reference=source_ref,
                        )
                    )
                    inserted += 1
            await session.commit()

        return PresetApplyResult(success=True, inserted=inserted, updated=updated, skipped=skipped)

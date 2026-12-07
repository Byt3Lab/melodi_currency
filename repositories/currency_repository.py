from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import delete as sqla_delete, func, or_, select, update as sqla_update

from modules.melodi_currency.config import CurrencyConfig
from modules.melodi_currency.models.currency_model import CurrencyModel, ExchangeRateModel


class CurrencyRepository:
    def __init__(self, module: Any) -> None:
        self.module = module

    def _clamp_pagination(self, limit: int | None, offset: int | None) -> tuple[int, int]:
        lim = CurrencyConfig.DEFAULT_LIMIT if limit is None else max(1, min(int(limit), CurrencyConfig.MAX_LIMIT))
        off = 0 if offset is None else max(0, int(offset))
        return lim, off

    async def get_stats(self) -> dict[str, Any]:
        async with self.module.app.db.get_session() as session:
            total_currencies = int((await session.execute(select(func.count(CurrencyModel.code)))).scalar() or 0)
            active_currencies = int(
                (
                    await session.execute(
                        select(func.count(CurrencyModel.code)).where(CurrencyModel.is_active.is_(True))
                    )
                ).scalar()
                or 0
            )
            total_rates = int((await session.execute(select(func.count(ExchangeRateModel.id)))).scalar() or 0)
            base_curr = (
                await session.execute(select(CurrencyModel.code).where(CurrencyModel.is_base.is_(True)).limit(1))
            ).scalar_one_or_none()
            return {
                "currencies": total_currencies,
                "active_currencies": active_currencies,
                "rates": total_rates,
                "base_currency": base_curr,
            }

    # ─── Currencies ────────────────────────────────────────────────────────────

    async def list_currencies(
        self,
        *,
        search: str | None = None,
        active_only: bool = False,
        source_module: str | None = None,
        codes: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> tuple[list[CurrencyModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(CurrencyModel)
            if active_only:
                stmt = stmt.where(CurrencyModel.is_active.is_(True))
            if source_module:
                stmt = stmt.where(CurrencyModel.source_module == source_module.strip())
            if codes:
                norm = [str(c).strip().upper() for c in codes if c]
                if norm:
                    stmt = stmt.where(CurrencyModel.code.in_(norm))
            if search:
                q = search.strip().lower()
                stmt = stmt.where(
                    or_(
                        func.lower(CurrencyModel.code).contains(q),
                        func.lower(CurrencyModel.name).contains(q),
                        func.lower(CurrencyModel.symbol).contains(q),
                    )
                )

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(CurrencyModel.is_base.desc(), CurrencyModel.code.asc())
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_currency(self, code: str, session: Any = None) -> CurrencyModel | None:
        norm = code.strip().upper()
        if session is not None:
            res = await session.execute(select(CurrencyModel).where(CurrencyModel.code == norm))
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(select(CurrencyModel).where(CurrencyModel.code == norm))
            return res.scalar_one_or_none()

    async def get_base_currency(self, session: Any = None) -> CurrencyModel | None:
        if session is not None:
            res = await session.execute(select(CurrencyModel).where(CurrencyModel.is_base.is_(True)).limit(1))
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(select(CurrencyModel).where(CurrencyModel.is_base.is_(True)).limit(1))
            return res.scalar_one_or_none()

    async def clear_base_flag(self, session: Any) -> None:
        await session.execute(sqla_update(CurrencyModel).values(is_base=False))

    async def create_currency(self, data: dict[str, Any], session: Any = None) -> CurrencyModel:
        if session is not None:
            obj = CurrencyModel(**data)
            session.add(obj)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = CurrencyModel(**data)
            own_session.add(obj)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def update_currency(self, code: str, data: dict[str, Any], session: Any = None) -> CurrencyModel | None:
        norm = code.strip().upper()
        if session is not None:
            obj = await self.get_currency(norm, session=session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await session.flush()
            await session.refresh(obj)
            return obj
        async with self.module.app.db.get_session() as own_session:
            obj = await self.get_currency(norm, session=own_session)
            if not obj:
                return None
            for k, v in data.items():
                setattr(obj, k, v)
            await own_session.commit()
            await own_session.refresh(obj)
            return obj

    async def delete_currency(self, code: str, session: Any) -> None:
        norm = code.strip().upper()
        await session.execute(sqla_delete(CurrencyModel).where(CurrencyModel.code == norm))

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
    ) -> tuple[list[ExchangeRateModel], int]:
        lim, off = self._clamp_pagination(limit, offset)
        async with self.module.app.db.get_session() as session:
            stmt = select(ExchangeRateModel)
            if from_currency:
                stmt = stmt.where(ExchangeRateModel.from_currency == from_currency.strip().upper())
            if to_currency:
                stmt = stmt.where(ExchangeRateModel.to_currency == to_currency.strip().upper())
            if source_module:
                stmt = stmt.where(ExchangeRateModel.source_module == source_module.strip())
            if active_only:
                stmt = stmt.where(ExchangeRateModel.is_active.is_(True))

            total = int((await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0)
            rows = (
                await session.execute(
                    stmt.order_by(
                        ExchangeRateModel.from_currency.asc(), ExchangeRateModel.to_currency.asc()
                    )
                    .limit(lim)
                    .offset(off)
                )
            ).scalars().all()
            return list(rows), total

    async def get_rate_by_id(self, rate_id: int, session: Any = None) -> ExchangeRateModel | None:
        if session is not None:
            res = await session.execute(select(ExchangeRateModel).where(ExchangeRateModel.id == int(rate_id)))
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(select(ExchangeRateModel).where(ExchangeRateModel.id == int(rate_id)))
            return res.scalar_one_or_none()

    async def get_rate_pair(self, from_curr: str, to_curr: str, session: Any = None) -> ExchangeRateModel | None:
        f_code = from_curr.strip().upper()
        t_code = to_curr.strip().upper()
        if session is not None:
            res = await session.execute(
                select(ExchangeRateModel).where(
                    ExchangeRateModel.from_currency == f_code,
                    ExchangeRateModel.to_currency == t_code,
                )
            )
            return res.scalar_one_or_none()
        async with self.module.app.db.get_session() as own_session:
            res = await own_session.execute(
                select(ExchangeRateModel).where(
                    ExchangeRateModel.from_currency == f_code,
                    ExchangeRateModel.to_currency == t_code,
                )
            )
            return res.scalar_one_or_none()

    async def upsert_rate(self, data: dict[str, Any]) -> ExchangeRateModel:
        async with self.module.app.db.get_session() as session:
            existing = await self.get_rate_pair(data["from_currency"], data["to_currency"], session=session)
            if existing:
                for k, v in data.items():
                    setattr(existing, k, v)
                await session.commit()
                await session.refresh(existing)
                return existing
            obj = ExchangeRateModel(**data)
            session.add(obj)
            await session.commit()
            await session.refresh(obj)
            return obj

    async def delete_rate(self, rate_id: int, session: Any) -> None:
        await session.execute(sqla_delete(ExchangeRateModel).where(ExchangeRateModel.id == int(rate_id)))

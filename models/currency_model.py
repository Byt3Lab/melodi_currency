"""
modules/melodi_currency/models/currency_model.py
================================================
Modèles autonomes de devises et taux de change avec traçabilité `source_module`.
Zéro FK SQL physique inter-modules ; toutes les contraintes sont préfixées dynamiquement.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, Numeric, UniqueConstraint
from core.orm.model import (
    BaseModel,
    Boolean,
    DateTime,
    Integer,
    Mapped,
    String,
    mapped_column,
)
from modules.melodi_currency.config import CurrencyConfig, CurrencyTables


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class CurrencyModel(BaseModel):
    """Devise monétaire ISO 4217 (PK = code 3 lettres, ex: XAF, EUR, USD)."""

    __tablename__ = CurrencyTables.CURRENCIES
    __table_args__ = (
        CheckConstraint(
            "decimal_places >= 0 AND decimal_places <= 6",
            name=f"ck_{CurrencyTables.CURRENCIES}_decimal_places",
        ),
        Index(f"ix_{CurrencyTables.CURRENCIES}_active", "is_active"),
        Index(f"ix_{CurrencyTables.CURRENCIES}_base", "is_base"),
        Index(f"ix_{CurrencyTables.CURRENCIES}_source_module", "source_module"),
    )

    code: Mapped[str] = mapped_column(String(3), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    symbol: Mapped[str] = mapped_column(String(12), nullable=False)
    decimal_places: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    symbol_position: Mapped[str] = mapped_column(String(8), default="after", nullable=False)  # before | after
    is_base: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Traçabilité d'origine (ex: "melodi_currency" en mode manuel, ou module tiers)
    source_module: Mapped[str] = mapped_column(
        String(80), default=CurrencyConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def to_dict(self) -> dict:
        return {
            "id": self.code,
            "code": self.code,
            "name": self.name,
            "symbol": self.symbol,
            "decimal_places": int(self.decimal_places),
            "symbol_position": self.symbol_position,
            "is_base": bool(self.is_base),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class ExchangeRateModel(BaseModel):
    """Taux de change entre deux devises (from_currency → to_currency)."""

    __tablename__ = CurrencyTables.EXCHANGE_RATES
    __table_args__ = (
        UniqueConstraint(
            "from_currency",
            "to_currency",
            name=f"uq_{CurrencyTables.EXCHANGE_RATES}_pair",
        ),
        CheckConstraint("rate > 0", name=f"ck_{CurrencyTables.EXCHANGE_RATES}_rate_positive"),
        Index(f"ix_{CurrencyTables.EXCHANGE_RATES}_from_to", "from_currency", "to_currency"),
        Index(f"ix_{CurrencyTables.EXCHANGE_RATES}_source_module", "source_module"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    from_currency: Mapped[str] = mapped_column(
        String(3),
        ForeignKey(
            f"{CurrencyTables.CURRENCIES}.code",
            name=f"fk_{CurrencyTables.EXCHANGE_RATES}_from_currency",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    to_currency: Mapped[str] = mapped_column(
        String(3),
        ForeignKey(
            f"{CurrencyTables.CURRENCIES}.code",
            name=f"fk_{CurrencyTables.EXCHANGE_RATES}_to_currency",
            ondelete="CASCADE",
        ),
        nullable=False,
    )
    rate: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Traçabilité d'origine (ex: "melodi_currency", "melodi_automation", "byt3lab_asso")
    source_module: Mapped[str] = mapped_column(
        String(80), default=CurrencyConfig.DEFAULT_SOURCE_MODULE, nullable=False
    )
    source_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    effective_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "from_currency": self.from_currency,
            "to_currency": self.to_currency,
            "rate": float(self.rate),
            "rate_str": str(self.rate),
            "is_active": bool(self.is_active),
            "source_module": self.source_module,
            "source_reference": self.source_reference,
            "effective_at": self.effective_at.isoformat() if self.effective_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

from __future__ import annotations

from core import get_prefix_table
from core.db.base_module_tables import BaseModuleTables

MODULE_NAME = "melodi_currency"
PREFIX_TABLE = get_prefix_table(MODULE_NAME)


class CurrencyTables(BaseModuleTables):
    """Tables SQL dynamiquement préfixées pour melodi_currency."""

    CURRENCIES = f"{PREFIX_TABLE}currencies"
    EXCHANGE_RATES = f"{PREFIX_TABLE}exchange_rates"


class CurrencyConfig:
    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500
    DEFAULT_BASE_CURRENCY = "XAF"
    DEFAULT_SOURCE_MODULE = "melodi_currency"

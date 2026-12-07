from __future__ import annotations

from typing import Any, List, Optional, TypedDict


class ListCurrenciesPayload(TypedDict, total=False):
    search: str
    active_only: bool
    codes: List[str]
    source_module: str
    limit: int
    offset: int


class GetCurrencyPayload(TypedDict, total=False):
    code: str


class ConvertAmountPayload(TypedDict, total=False):
    amount: float | str
    from_currency: str
    to_currency: str


class ListRatesPayload(TypedDict, total=False):
    from_currency: str
    to_currency: str
    source_module: str
    active_only: bool
    limit: int
    offset: int


class FormatAmountPayload(TypedDict, total=False):
    amount: float | str
    currency_code: str


class BeforeDeleteFilterPayload(TypedDict, total=False):
    entity: Any
    entity_id: Any
    session: Any
    allowed: bool
    reason: Optional[str]

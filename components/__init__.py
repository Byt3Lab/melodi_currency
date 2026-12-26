"""Composants UI réutilisables (PageBuilder) du module ``melodi_currency``.

Responsabilité unique :
    Fournir le composant filtre de devise (``currency_filter_comp`` /
    ``render_currency_filter``) géré directement par ``melodi_currency``.
"""

from __future__ import annotations

from typing import Any

from core.page_builder import Component

MODULE_NAME = "melodi_currency"


def currency_filter_comp(context: dict[str, Any] | None = None) -> Component:
    """Instancie le composant PageBuilder ``currency_filter``."""
    comp = Component(module_name=MODULE_NAME, name="currency_filter", context=context)
    comp.add_template("components/filters/currency_filter.html")
    return comp


def render_currency_filter(
    selected_currency: str | None = None,
    selected_currencies: list[str] | None = None,
    allow_all: bool = True,
    is_multi: bool = False,
    param_name: str = "currency_code",
    label: str = "Devise",
    show_label: bool = True,
    mode: str = "submit",
    filter_id: str | None = None,
    css_class: str = "",
) -> Component:
    """Helper pour instancier le composant filtre devise autonome API-First."""
    return currency_filter_comp({
        "selected_currency": selected_currency,
        "selected_currencies": selected_currencies or [],
        "allow_all": allow_all,
        "is_multi": is_multi,
        "param_name": param_name,
        "label": label,
        "show_label": show_label,
        "mode": mode,
        "filter_id": filter_id,
        "css_class": css_class,
    })


__all__ = ["currency_filter_comp", "render_currency_filter"]

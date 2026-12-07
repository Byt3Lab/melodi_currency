from __future__ import annotations

from core.page_builder import Component, Page
from core.routing import Request, Response
from core.routing.decorator import require_permission
from base.components import admin_layout


class CurrencyWebController:
    """Contrôleur Web SPA pour MELODI Devises (/admin/melodi_currency/). Zéro requête DB."""

    @staticmethod
    @require_permission("melodi_currency.currency:read")
    async def index(request: Request, response: Response):
        content = Component(module_name="melodi_currency", name="currency_shell")
        content.add_template("spa/currency_shell.html")
        page = Page("MELODI Devises", admin_layout(content))
        return await response.render_page(page)

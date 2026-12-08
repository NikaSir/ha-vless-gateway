"""Integration-owned VLESS Gateway frontend panel."""

from __future__ import annotations

import asyncio
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import IntegrationNotFound, async_get_integration

from .const import DOMAIN, PANEL_UI_VERSION

PANEL_ID = "vless-gateway"
PANEL_TITLE = "VLESS Gateway"
PANEL_URL_PATH = "dashboard-vless-gateway"
PANEL_PARENT_ROUTE = "/home/overview"
PANEL_ICON = "mdi:shield-lock-outline"
PANEL_WEB_COMPONENT = "vless-gateway-panel"
PANEL_TEMPLATE_VERSION = "2.2"
PANEL_STATIC_URL = "/vless_gateway_panel"
PANEL_STATIC_REGISTERED = "panel_static_registered"
PANEL_DIRECTORY = Path(__file__).parent / "frontend"
PANEL_BUNDLE = "vless-gateway-panel.js"

PANEL_METADATA = {
    "id": PANEL_ID,
    "title": PANEL_TITLE,
    "path": f"/{PANEL_URL_PATH}",
    "parent_route": PANEL_PARENT_ROUTE,
    "icon": PANEL_ICON,
    "owner": DOMAIN,
    "preferred_view": "overview",
    "ui_version": PANEL_UI_VERSION,
    "template_version": PANEL_TEMPLATE_VERSION,
    "frontend_bundle": PANEL_BUNDLE,
    "read_only": True,
    "tabs": [
        ["overview", "mdi:view-dashboard-outline", "Обзор"],
        ["routes", "mdi:routes", "Маршруты"],
        ["traffic", "mdi:chart-areaspline", "Трафик"],
        ["diagnostics", "mdi:stethoscope", "Диагн."],
    ],
    # Real entity IDs are introduced only after the gateway API contract is
    # verified. The frontend treats this mapping as the sole source of live
    # overview/route/traffic roles and never guesses an entity ID.
    "entity_roles": {},
}


async def async_register_panel(hass: HomeAssistant, entity_roles=None) -> None:
    """Register the VLESS Gateway panel and static frontend."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    lock = domain_data.setdefault("panel_lock", asyncio.Lock())
    roles = dict(entity_roles or {})
    async with lock:
        current_panel = hass.data.get(frontend.DATA_PANELS, {}).get(PANEL_URL_PATH)
        if current_panel is not None:
            if current_panel is not domain_data.get("panel"):
                return
            if domain_data.get("panel_roles") == roles:
                return
        if not domain_data.get(PANEL_STATIC_REGISTERED):
            await hass.http.async_register_static_paths(
                [
                    StaticPathConfig(
                        PANEL_STATIC_URL, str(PANEL_DIRECTORY), cache_headers=False
                    )
                ]
            )
            domain_data[PANEL_STATIC_REGISTERED] = True
        try:
            version = (await async_get_integration(hass, DOMAIN)).version
            integration_version = str(version) if version is not None else None
        except IntegrationNotFound:
            integration_version = None
        # Another integration may register the path while version lookup is pending.
        current_panel = hass.data.get(frontend.DATA_PANELS, {}).get(PANEL_URL_PATH)
        if current_panel is not None:
            if current_panel is not domain_data.get("panel"):
                return
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        await panel_custom.async_register_panel(
            hass=hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name=PANEL_WEB_COMPONENT,
            sidebar_title=PANEL_TITLE,
            sidebar_icon=PANEL_ICON,
            module_url=f"{PANEL_STATIC_URL}/{PANEL_BUNDLE}?v={PANEL_UI_VERSION}",
            embed_iframe=False,
            require_admin=False,
            handle_safe_area=True,
            config={
                **PANEL_METADATA,
                "entity_roles": roles,
                "integration_version": integration_version,
            },
        )
        domain_data["panel"] = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
        domain_data["panel_roles"] = roles


async def async_unregister_panel(hass: HomeAssistant) -> None:
    """Remove only the panel registered by this integration."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    lock = domain_data.setdefault("panel_lock", asyncio.Lock())
    async with lock:
        owned_panel = domain_data.pop("panel", None)
        domain_data.pop("panel_roles", None)
        if owned_panel is not None and (
            hass.data.get(frontend.DATA_PANELS, {}).get(PANEL_URL_PATH) is owned_panel
        ):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)

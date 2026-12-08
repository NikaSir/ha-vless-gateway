"""VLESS Gateway panel integration."""

from __future__ import annotations

import asyncio
from typing import Any

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import websocket_api
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryChange,
    ConfigEntryState,
    SIGNAL_CONFIG_ENTRY_CHANGED,
)
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.typing import ConfigType

from .api import GatewayClient
from .const import DOMAIN
from .coordinator import GatewayCoordinator
from .panel import async_register_panel, async_unregister_panel
from .roles import BINARY_ROLES, SENSOR_ROLES

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]


def _entity_roles(hass, entry):
    roles = {}
    prefix = f"{entry.entry_id}_"
    for entity in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id):
        if entity.platform == DOMAIN and entity.unique_id.startswith(prefix):
            role = entity.unique_id[len(prefix) :]
            if role in SENSOR_ROLES or role in BINARY_ROLES:
                roles[role] = entity.entity_id
    return roles


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Expose the authenticated refresh command and track disabled entries."""
    websocket_api.async_register_command(hass, _websocket_refresh)

    async def entry_changed(change: ConfigEntryChange, entry: ConfigEntry) -> None:
        # HA bypasses async_unload_entry when a disabled entry was still retrying.
        if (
            entry.domain == DOMAIN
            and change == ConfigEntryChange.UPDATED
            and entry.disabled_by is not None
            and entry.state == ConfigEntryState.NOT_LOADED
        ):
            await _async_release_panel(hass, entry)

    async_dispatcher_connect(hass, SIGNAL_CONFIG_ENTRY_CHANGED, entry_changed)
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/refresh"})
@websocket_api.async_response
async def _websocket_refresh(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Refresh the loaded gateway coordinator without exposing telemetry or secrets."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    entry = next(
        (
            entry
            for entry in hass.config_entries.async_entries(DOMAIN)
            if entry.state == ConfigEntryState.LOADED and entry.entry_id in domain_data
        ),
        None,
    )
    msg_id = msg["id"]
    if entry is None:
        connection.send_error(msg_id, "not_ready", "Gateway data is not available")
        return
    if not connection.user.is_admin and not any(
        connection.user.permissions.check_entity(entity_id, POLICY_READ)
        for entity_id in _entity_roles(hass, entry).values()
    ):
        connection.send_error(msg_id, "unauthorized", "Gateway data is not accessible")
        return

    lock = domain_data.setdefault("refresh_lock", asyncio.Lock())
    if lock.locked():
        connection.send_error(msg_id, "busy", "A gateway refresh is in progress")
        return
    coordinator = domain_data[entry.entry_id]
    async with lock:
        await coordinator.async_refresh()
    if (
        entry.state != ConfigEntryState.LOADED
        or domain_data.get(entry.entry_id) is not coordinator
        or not coordinator.last_update_success
        or coordinator.data is None
    ):
        connection.send_error(msg_id, "refresh_failed", "Gateway refresh failed")
        return
    connection.send_result(msg_id, {"success": True})


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Register the integration-owned VLESS Gateway panel."""
    domain_data = hass.data.setdefault(DOMAIN, {})
    await async_register_panel(hass, _entity_roles(hass, entry))
    # Existing scaffold entries retain their panel until explicitly reconfigured.
    if not entry.data.get("base_url") or not entry.data.get("api_token"):
        return True
    client = GatewayClient(
        entry.data["base_url"],
        entry.data["api_token"],
        async_get_clientsession(hass),
        allow_http=entry.data.get("allow_http", False),
    )
    coordinator = GatewayCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    domain_data[entry.entry_id] = coordinator

    async def registry_changed(event):
        if entry.state == ConfigEntryState.LOADED:
            await async_register_panel(hass, _entity_roles(hass, entry))

    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, registry_changed)
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_register_panel(hass, _entity_roles(hass, entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unregister the panel when the config entry unloads."""
    if entry.entry_id in hass.data.get(DOMAIN, {}):
        if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
            return False
        hass.data[DOMAIN].pop(entry.entry_id, None)
    await _async_release_panel(hass, entry)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Remove an owned panel even if entry setup never succeeded."""
    await _async_release_panel(hass, entry)


async def _async_release_panel(hass: HomeAssistant, entry: ConfigEntry) -> None:
    retained = next(
        (
            candidate
            for candidate in hass.config_entries.async_entries(DOMAIN)
            if candidate.entry_id != entry.entry_id and candidate.disabled_by is None
        ),
        None,
    )
    if retained is None:
        await async_unregister_panel(hass)
    else:
        await async_register_panel(hass, _entity_roles(hass, retained))


async def async_migrate_entry(hass, entry):
    if entry.version > 2:
        return False
    if entry.version < 2:
        hass.config_entries.async_update_entry(entry, version=2)
    return True

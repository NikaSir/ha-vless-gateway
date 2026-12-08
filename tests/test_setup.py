import json
from datetime import timedelta
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.components import frontend
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.vless_gateway.api import GatewayClient, GatewayError
from custom_components.vless_gateway.panel import PANEL_URL_PATH


GATEWAY_STATUS = {
    "status": {
        "schema_version": "1",
        "state": "healthy",
        "freshness": {"available": True, "age_seconds": 1, "stale": False},
        "data": {
            "state": "healthy",
            "mode": "auto",
            "active_route": {"available": True, "value": "de"},
        },
    }
}


@pytest.fixture
def gateway_entry(hass):
    entry = MockConfigEntry(
        domain="vless_gateway",
        unique_id="vless_gateway",
        version=2,
        data={
            "base_url": "https://gateway.example",
            "api_token": "test-only-token",
            "allow_http": False,
        },
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.asyncio
async def test_real_platforms_register_roles_without_guessing_entity_ids(hass, gateway_entry):
    entry = gateway_entry
    with patch.object(
        GatewayClient, "async_refresh", new_callable=AsyncMock, return_value=GATEWAY_STATUS
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        registry = er.async_get(hass)
        entities = [
            e for e in registry.entities.values() if e.config_entry_id == entry.entry_id
        ]
        assert len(entities) == 19
        assert any(e.unique_id.endswith("_active_route") for e in entities)
        panel = hass.data[frontend.DATA_PANELS]["dashboard-vless-gateway"]
        manifest_path = Path(__file__).resolve().parents[1] / "custom_components/vless_gateway/manifest.json"
        assert panel.config["integration_version"] == json.loads(manifest_path.read_text())["version"]
        assert set(panel.config["entity_roles"].values()) == {
            e.entity_id for e in entities
        }
        assert all(
            "test-only-token" not in str(hass.states.get(e.entity_id).attributes)
            for e in entities
        )
        assert await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.asyncio
async def test_original_route_survives_first_failure_and_automatic_retry(hass, gateway_entry):
    entry = gateway_entry

    async def gateway_unavailable():
        panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]
        assert panel.config["entity_roles"] == {}
        raise GatewayError("Gateway is offline")

    with patch.object(GatewayClient, "async_refresh", side_effect=gateway_unavailable) as refresh:
        assert not await hass.config_entries.async_setup(entry.entry_id)
        assert entry.state is ConfigEntryState.SETUP_RETRY
        assert frontend.async_panel_exists(hass, PANEL_URL_PATH)
        assert hass.data[frontend.DATA_PANELS][PANEL_URL_PATH].config["entity_roles"] == {}

        refresh.side_effect = None
        refresh.return_value = GATEWAY_STATUS
        async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=30))
        await hass.async_block_till_done(wait_background_tasks=True)

        assert entry.state is ConfigEntryState.LOADED
        assert refresh.await_count == 2
        assert len(hass.data[frontend.DATA_PANELS][PANEL_URL_PATH].config["entity_roles"]) == 19
        assert await hass.config_entries.async_unload(entry.entry_id)
        assert not frontend.async_panel_exists(hass, PANEL_URL_PATH)


@pytest.mark.asyncio
async def test_removing_retrying_entry_removes_its_panel(hass, gateway_entry):
    with patch.object(GatewayClient, "async_refresh", side_effect=GatewayError):
        assert not await hass.config_entries.async_setup(gateway_entry.entry_id)
        assert frontend.async_panel_exists(hass, PANEL_URL_PATH)

    await hass.config_entries.async_remove(gateway_entry.entry_id)

    assert not frontend.async_panel_exists(hass, PANEL_URL_PATH)


@pytest.mark.asyncio
async def test_disabling_retrying_entry_removes_its_panel(hass, gateway_entry):
    with patch.object(GatewayClient, "async_refresh", side_effect=GatewayError):
        assert not await hass.config_entries.async_setup(gateway_entry.entry_id)
        assert frontend.async_panel_exists(hass, PANEL_URL_PATH)
        assert await hass.config_entries.async_set_disabled_by(
            gateway_entry.entry_id, ConfigEntryDisabler.USER
        )
        await hass.async_block_till_done()

    assert not frontend.async_panel_exists(hass, PANEL_URL_PATH)


@pytest.mark.asyncio
async def test_existing_foreign_panel_survives_setup_and_unload(hass, gateway_entry):
    frontend.async_register_built_in_panel(hass, "test-foreign", frontend_url_path=PANEL_URL_PATH)
    foreign_panel = hass.data[frontend.DATA_PANELS][PANEL_URL_PATH]

    with patch.object(GatewayClient, "async_refresh", return_value=GATEWAY_STATUS):
        assert await hass.config_entries.async_setup(gateway_entry.entry_id)
        await hass.async_block_till_done()
        assert hass.data[frontend.DATA_PANELS][PANEL_URL_PATH] is foreign_panel
        assert await hass.config_entries.async_unload(gateway_entry.entry_id)
        assert hass.data[frontend.DATA_PANELS][PANEL_URL_PATH] is foreign_panel


@pytest.mark.asyncio
async def test_panel_registered_during_version_lookup_is_preserved(hass, gateway_entry):
    async def resolve_integration(hass, domain):
        if not frontend.async_panel_exists(hass, PANEL_URL_PATH):
            frontend.async_register_built_in_panel(
                hass, "test-foreign", frontend_url_path=PANEL_URL_PATH
            )
        return await async_get_integration(hass, domain)

    with (
        patch.object(GatewayClient, "async_refresh", return_value=GATEWAY_STATUS),
        patch(
            "custom_components.vless_gateway.panel.async_get_integration",
            side_effect=resolve_integration,
        ),
    ):
        assert await hass.config_entries.async_setup(gateway_entry.entry_id)
        assert await hass.config_entries.async_unload(gateway_entry.entry_id)

    assert hass.data[frontend.DATA_PANELS][PANEL_URL_PATH].component_name == "test-foreign"


@pytest.mark.asyncio
async def test_refresh_command_acknowledges_only_a_successful_poll(
    hass, gateway_entry, hass_ws_client
):
    with patch.object(GatewayClient, "async_refresh", return_value=GATEWAY_STATUS) as refresh:
        assert await hass.config_entries.async_setup(gateway_entry.entry_id)
        await hass.async_block_till_done()
        websocket = await hass_ws_client(hass)

        await websocket.send_json({"id": 1, "type": "vless_gateway/refresh"})
        response = await websocket.receive_json()
        assert response["success"]
        assert response["result"] == {"success": True}
        assert refresh.await_count == 2

        refresh.side_effect = GatewayError("test-only-token")
        await websocket.send_json({"id": 2, "type": "vless_gateway/refresh"})
        response = await websocket.receive_json()
        assert not response["success"]
        assert response["error"]["code"] == "refresh_failed"
        assert "test-only-token" not in str(response)
        assert frontend.async_panel_exists(hass, PANEL_URL_PATH)

        assert await hass.config_entries.async_unload(gateway_entry.entry_id)
        await websocket.send_json({"id": 3, "type": "vless_gateway/refresh"})
        response = await websocket.receive_json()
        assert not response["success"]
        assert response["error"]["code"] == "not_ready"

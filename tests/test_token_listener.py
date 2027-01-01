"""Offline checks for the synchronous Tuya SDK callback."""

import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from homeassistant.core import HomeAssistant

from custom_components.scandia_fireplace.coordinator import TokenListener


@pytest.mark.asyncio
async def test_token_refresh_on_event_loop(tmp_path):
    """Persist a rotation on the HA loop, preserving other entry data."""
    hass = HomeAssistant(str(tmp_path))
    entry = SimpleNamespace(entry_id="fixture", data={"mode": "cloud"})
    entries = hass.config_entries = Mock()
    entries.async_get_entry.return_value = entry
    deliveries = []

    def record_update(target, *, data):
        deliveries.append((asyncio.get_running_loop(), target, data))

    entries.async_update_entry.side_effect = record_update
    listener = TokenListener(hass, entry)
    await hass.async_add_executor_job(listener.update_token, {"t": 2})
    await hass.async_block_till_done()
    assert deliveries == [(hass.loop, entry, {"mode": "cloud", "token_info": {"t": 2}})]


@pytest.mark.asyncio
async def test_ignore_removed_and_transient_entries(tmp_path):
    """Discard a late callback after removal and during setup discovery."""
    hass = HomeAssistant(str(tmp_path))
    entries = hass.config_entries = Mock()
    entries.async_get_entry.return_value = None
    for entry in (None, SimpleNamespace(entry_id="fixture", data={})):
        listener = TokenListener(hass, entry)
        await hass.async_add_executor_job(listener.update_token, {"t": 2})
    await hass.async_block_till_done()
    entries.async_update_entry.assert_not_called()

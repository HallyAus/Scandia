"""Offline checks for the diagnostics download."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from homeassistant.components.diagnostics import REDACTED

from custom_components.scandia_fireplace.diagnostics import (
    async_get_config_entry_diagnostics,
)


@pytest.mark.asyncio
async def test_local_identifiers_are_redacted():
    """Keep troubleshooting fields without disclosing a LAN address or ID."""
    entry = SimpleNamespace(
        data={
            "mode": "local",
            "host": "fixture.invalid",
            "device_id": "fixture-device",
            "local_key": "fixture-key",
            "user_code": "fixture-user",
            "terminal_id": "fixture-terminal",
            "protocol_version": "3.3",
        },
        options={},
        runtime_data=SimpleNamespace(addr={"power": "1"}, data={"1": False}),
    )
    result = await async_get_config_entry_diagnostics(Mock(), entry)
    for key in ("host", "device_id", "local_key", "user_code", "terminal_id"):
        assert result["config"][key] == REDACTED
    assert result["config"]["protocol_version"] == "3.3"
    assert result["address_map"] == {"power": "1"}
    assert result["raw_status"] == {"1": False}
    assert entry.data["host"] == "fixture.invalid"
    assert entry.data["device_id"] == "fixture-device"

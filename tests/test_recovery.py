"""Local polls keep running while rediscovery backs off."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.scandia_fireplace.coordinator import ScandiaLocalCoordinator


def _coordinator(hass):
    coordinator = object.__new__(ScandiaLocalCoordinator)
    coordinator.hass = hass
    coordinator.entry = SimpleNamespace(entry_id="fixture")
    coordinator._status = Mock(side_effect=OSError("offline"))
    coordinator._async_recover = AsyncMock(return_value=False)
    return coordinator


def _hass():
    return SimpleNamespace(
        data={},
        loop=Mock(),
        async_add_executor_job=AsyncMock(side_effect=lambda fn: fn()),
    )


@pytest.mark.asyncio
async def test_recovery_cooldown_and_reset():
    hass = _hass()
    c = _coordinator(hass)
    for now, attempts in [
        (0, 1),
        (30, 1),
        (60, 2),
        (179, 2),
        (180, 3),
        (420, 4),
        (900, 5),
        (1799, 5),
        (1800, 6),
    ]:
        hass.loop.time.return_value = now
        with pytest.raises(UpdateFailed):
            await c._async_update_data()
        assert c._async_recover.await_count == attempts
    assert c._status.call_count == 9
    c._status.side_effect = [{"1": False}, OSError("offline")]
    assert await c._async_update_data() == {"1": False}
    with pytest.raises(UpdateFailed):
        await c._async_update_data()
    assert c._async_recover.await_count == 7


@pytest.mark.asyncio
async def test_setup_retries_share_backoff_but_other_entries_do_not():
    hass = _hass()
    hass.loop.time.return_value = 10
    first = _coordinator(hass)
    with pytest.raises(UpdateFailed):
        await first._async_update_data()
    second = _coordinator(hass)
    with pytest.raises(UpdateFailed):
        await second._async_update_data()
    second._async_recover.assert_not_awaited()
    second.entry.entry_id = "different"
    with pytest.raises(UpdateFailed):
        await second._async_update_data()
    second._async_recover.assert_awaited_once()


@pytest.mark.asyncio
async def test_changed_address_retries_immediately_and_failure_is_bounded():
    hass = _hass()
    hass.loop.time.return_value = 0
    c = _coordinator(hass)
    c._async_recover.return_value = True
    with pytest.raises(UpdateFailed):
        await c._async_update_data()
    assert c._status.call_count == 2
    hass.loop.time.return_value = 60
    c._status.side_effect = [OSError("offline"), {"1": True}]
    assert await c._async_update_data() == {"1": True}
    assert c._async_recover.await_count == 2

"""Coordinator: live state via SSE, with polling as a fallback."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import HubAuthError, HubClient, HubError
from .const import DOMAIN, POLL_INTERVAL

_LOGGER = logging.getLogger(__name__)

ERROR_TEXT = {
    "no_active_device": "Nothing is playing on any Psysonic device",
    "volume_on_device": "This device's volume can only be changed on the device itself",
    "server_mismatch": "That device uses a different music server or account",
    "device_state_unknown": "The device hasn't reported that value yet",
    "unknown_device": "Unknown Psysonic device",
    "ambiguous_device": "More than one device matches that name",
    "cannot_connect": "Couldn't reach the hub",
}


class HassSonicCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Holds the latest /api/state payload for the default room."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: HubClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=POLL_INTERVAL),
        )
        self.client = client
        # When the current position_sec was valid (the hub advances it to request time).
        self.received_at: datetime | None = None
        # True while the /api/events stream is open and delivering.
        self.stream_connected = False

    # ---- convenience accessors ----------------------------------------
    @property
    def state(self) -> dict[str, Any]:
        return self.data or {}

    @property
    def track(self) -> dict[str, Any]:
        return self.state.get("track") or {}

    @property
    def devices(self) -> list[dict[str, Any]]:
        return self.state.get("devices") or []

    @property
    def active_device(self) -> dict[str, Any]:
        return self.state.get("active_device") or {}

    def device_names(self) -> list[str]:
        names: list[str] = []
        for dev in self.devices:
            name = dev.get("name")
            if name and name not in names:
                names.append(name)
        return names

    # ---- commands -----------------------------------------------------
    async def async_command(self, action: str, body: dict[str, Any] | None = None) -> None:
        """Send a control command; turn hub errors into readable HA errors."""
        try:
            await self.client.command(action, body)
        except HubError as err:
            msg = ERROR_TEXT.get(err.code, err.code)
            raise HomeAssistantError(f"Psysonic Hub: {msg}") from err

    async def async_transfer(self, device_name: str) -> None:
        """Move playback to a device, by its display name."""
        dev = next((d for d in self.devices if d.get("name") == device_name), None)
        await self.async_command("transfer", {"device": dev["id"] if dev else device_name})

    # ---- polling ------------------------------------------------------
    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await self.client.get_state()
        except HubAuthError as err:
            raise UpdateFailed("Psysonic Hub rejected the API token") from err
        except HubError as err:
            if err.status == 404:
                # e.g. no room yet (nothing has played since the hub started)
                data = {}
            else:
                raise UpdateFailed(f"Error talking to Psysonic Hub: {err.code}") from err
        self.received_at = dt_util.utcnow()
        return data

    # ---- live events --------------------------------------------------
    def start_listener(self) -> None:
        """Start the SSE listener; it is cancelled automatically on unload."""
        assert self.config_entry is not None
        self.config_entry.async_create_background_task(
            self.hass, self._listen(), f"{DOMAIN}_events"
        )

    def _set_stream(self, connected: bool) -> None:
        if self.stream_connected != connected:
            self.stream_connected = connected
            self.async_update_listeners()

    async def _listen(self) -> None:
        backoff = 1
        try:
            while True:
                try:
                    async for event, data in self.client.iter_events():
                        backoff = 1
                        if event == "state":
                            self.stream_connected = True
                            self.received_at = dt_util.utcnow()
                            self.async_set_updated_data(data)
                    _LOGGER.debug("Psysonic Hub event stream closed, reconnecting")
                except HubAuthError:
                    _LOGGER.error(
                        "Psysonic Hub rejected the token for /api/events; using polling only"
                    )
                    self._set_stream(False)
                    return
                except HubError as err:
                    _LOGGER.debug("Psysonic Hub event stream error: %s", err.code)
                self._set_stream(False)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 60)
        finally:
            self.stream_connected = False

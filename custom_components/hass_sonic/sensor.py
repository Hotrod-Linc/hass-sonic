"""Sensors for Psysonic Hub."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassSonicConfigEntry
from .entity import HassSonicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassSonicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [
            NowPlayingSensor(c, entry, "now_playing"),
            ActiveDeviceSensor(c, entry, "active_device"),
            RoomSensor(c, entry, "room"),
            ConnectedDevicesSensor(c, entry, "connected_devices"),
        ]
    )


class NowPlayingSensor(HassSonicEntity, SensorEntity):
    """'Artist – Title' of the current track."""

    _attr_name = "Now playing"
    _attr_icon = "mdi:music-note"

    @property
    def native_value(self) -> str | None:
        t = self.coordinator.track
        if not t.get("title"):
            return None
        value = f"{t['artist']} – {t['title']}" if t.get("artist") else t["title"]
        return value[:255]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        t = self.coordinator.track
        return {
            "title": t.get("title"),
            "artist": t.get("artist"),
            "album": t.get("album"),
            "track_id": t.get("id"),
            "album_id": t.get("album_id"),
            "artist_id": t.get("artist_id"),
            "duration_sec": t.get("duration_sec"),
        }


class ActiveDeviceSensor(HassSonicEntity, SensorEntity):
    """Name of the device that's currently playing."""

    _attr_name = "Active device"
    _attr_icon = "mdi:speaker-play"

    @property
    def native_value(self) -> str | None:
        return self.coordinator.active_device.get("name")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.active_device
        return {"device_id": d.get("id"), "kind": d.get("kind")}


class RoomSensor(HassSonicEntity, SensorEntity):
    """Current room (music server + account)."""

    _attr_name = "Room"
    _attr_icon = "mdi:server-network"

    @property
    def native_value(self) -> str | None:
        state = self.coordinator.state
        room_id = state.get("room")
        for room in state.get("rooms") or []:
            if room.get("id") == room_id and room.get("name"):
                return room["name"]
        return room_id

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self.coordinator.state
        return {
            "room_id": state.get("room"),
            "rooms": [r.get("name") or r.get("id") for r in state.get("rooms") or []],
        }


class ConnectedDevicesSensor(HassSonicEntity, SensorEntity):
    """Number of connected Psysonic players."""

    _attr_name = "Connected devices"
    _attr_icon = "mdi:devices"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        return len(self.coordinator.devices)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"devices": self.coordinator.device_names()}

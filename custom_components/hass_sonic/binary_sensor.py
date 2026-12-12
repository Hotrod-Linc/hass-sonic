"""Binary sensors for Psysonic Hub."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassSonicConfigEntry
from .coordinator import HassSonicCoordinator
from .entity import HassSonicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassSonicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [PlayingBinarySensor(c, entry, "playing"), HubConnectedBinarySensor(c, entry, "hub_connected")]
    )

    # One "<device> online" sensor per Psysonic device, added as new devices appear.
    # Once created it stays, and turns off while that device is disconnected.
    known: set[str] = set()

    @callback
    def _add_new_devices() -> None:
        new = []
        for dev in c.devices:
            dev_id = dev.get("id")
            if dev_id and dev_id not in known:
                known.add(dev_id)
                new.append(DeviceOnlineBinarySensor(c, entry, dev_id, dev.get("name") or dev_id))
        if new:
            async_add_entities(new)

    _add_new_devices()
    entry.async_on_unload(c.async_add_listener(_add_new_devices))


class PlayingBinarySensor(HassSonicEntity, BinarySensorEntity):
    """On while music is playing."""

    _attr_name = "Playing"
    _attr_icon = "mdi:play-circle"

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.state.get("playing"))


class HubConnectedBinarySensor(HassSonicEntity, BinarySensorEntity):
    """On while HA has a live event stream from the hub."""

    _attr_name = "Hub connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        return True  # this sensor's whole job is to report the connection

    @property
    def is_on(self) -> bool:
        return self.coordinator.stream_connected


class DeviceOnlineBinarySensor(HassSonicEntity, BinarySensorEntity):
    """On while a given Psysonic device is connected to the hub."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(
        self, coordinator: HassSonicCoordinator, entry: HassSonicConfigEntry, dev_id: str, name: str
    ) -> None:
        super().__init__(coordinator, entry, f"device_{dev_id}")
        self._dev_id = dev_id
        self._attr_name = f"{name} online"

    @property
    def _device(self) -> dict[str, Any] | None:
        return next((d for d in self.coordinator.devices if d.get("id") == self._dev_id), None)

    @property
    def is_on(self) -> bool:
        return self._device is not None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        dev = self._device or {}
        return {
            "device_id": self._dev_id,
            "kind": dev.get("kind"),
            "active": dev.get("active"),
            "room": dev.get("room"),
        }

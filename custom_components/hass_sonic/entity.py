"""Base entity shared by all HASS-Sonic platforms."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HassSonicCoordinator


class HassSonicEntity(CoordinatorEntity[HassSonicCoordinator]):
    """All entities hang off one "HASS-Sonic Hub" device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HassSonicCoordinator, entry: ConfigEntry, key: str | None) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = entry.entry_id if key is None else f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            model="Psysonic Hub",
            configuration_url=coordinator.client.url,
        )

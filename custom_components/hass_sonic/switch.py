"""Switches for Psysonic Hub."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassSonicConfigEntry
from .entity import HassSonicEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassSonicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([ShuffleSwitch(entry.runtime_data, entry, "shuffle")])


class ShuffleSwitch(HassSonicEntity, SwitchEntity):
    """Shuffle on the active device."""

    _attr_name = "Shuffle"
    _attr_icon = "mdi:shuffle-variant"

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.state.get("shuffle")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_command("shuffle", {"value": True})

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_command("shuffle", {"value": False})

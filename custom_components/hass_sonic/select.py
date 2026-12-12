"""Selects for Psysonic Hub."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassSonicConfigEntry
from .entity import HassSonicEntity

REPEAT_OPTIONS = ["off", "all", "one"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassSonicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [RepeatSelect(c, entry, "repeat"), OutputDeviceSelect(c, entry, "output_device")]
    )


class RepeatSelect(HassSonicEntity, SelectEntity):
    """Repeat mode: off / all / one."""

    _attr_name = "Repeat"
    _attr_icon = "mdi:repeat"
    _attr_options = REPEAT_OPTIONS

    @property
    def current_option(self) -> str | None:
        value = self.coordinator.state.get("repeat")
        return value if value in REPEAT_OPTIONS else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_command("repeat", {"value": option})


class OutputDeviceSelect(HassSonicEntity, SelectEntity):
    """Which Psysonic device plays; choosing one moves playback there."""

    _attr_name = "Output device"
    _attr_icon = "mdi:speaker-multiple"

    @property
    def options(self) -> list[str]:
        return self.coordinator.device_names()

    @property
    def current_option(self) -> str | None:
        name = self.coordinator.active_device.get("name")
        return name if name in self.options else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_transfer(option)

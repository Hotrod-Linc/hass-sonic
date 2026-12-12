"""HASS-Sonic: a community Home Assistant integration for Psysonic Hub.

Not affiliated with or endorsed by the Psysonic project.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HubClient
from .const import CONF_API_TOKEN, CONF_URL
from .coordinator import HassSonicCoordinator

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.MEDIA_PLAYER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

type HassSonicConfigEntry = ConfigEntry[HassSonicCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: HassSonicConfigEntry) -> bool:
    """Set up Psysonic Hub from a config entry."""
    client = HubClient(
        async_get_clientsession(hass), entry.data[CONF_URL], entry.data[CONF_API_TOKEN]
    )
    coordinator = HassSonicCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    coordinator.start_listener()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HassSonicConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

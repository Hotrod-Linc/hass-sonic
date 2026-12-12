"""Media player entity for Psysonic Hub."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
    RepeatMode,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import HassSonicConfigEntry
from .coordinator import HassSonicCoordinator
from .entity import HassSonicEntity

REPEAT_TO_HA = {"off": RepeatMode.OFF, "all": RepeatMode.ALL, "one": RepeatMode.ONE}
REPEAT_FROM_HA = {v: k for k, v in REPEAT_TO_HA.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HassSonicConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([HassSonicMediaPlayer(entry.runtime_data, entry)])


class HassSonicMediaPlayer(HassSonicEntity, MediaPlayerEntity):
    """Follows whatever device is active in the hub's default room."""

    _attr_name = None
    _attr_media_content_type = MediaType.MUSIC
    _attr_supported_features = (
        MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.SEEK
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.SHUFFLE_SET
        | MediaPlayerEntityFeature.REPEAT_SET
        | MediaPlayerEntityFeature.SELECT_SOURCE
    )

    def __init__(self, coordinator: HassSonicCoordinator, entry: HassSonicConfigEntry) -> None:
        super().__init__(coordinator, entry, None)

    # ---- state helpers -------------------------------------------------
    @property
    def _data(self) -> dict[str, Any]:
        return self.coordinator.data or {}

    @property
    def _track(self) -> dict[str, Any]:
        return self._data.get("track") or {}

    @property
    def _devices(self) -> list[dict[str, Any]]:
        return self._data.get("devices") or []

    # ---- media player properties ---------------------------------------
    @property
    def state(self) -> MediaPlayerState:
        if not self._data.get("active_device"):
            return MediaPlayerState.IDLE
        if self._data.get("playing"):
            return MediaPlayerState.PLAYING
        return MediaPlayerState.PAUSED if self._track else MediaPlayerState.IDLE

    @property
    def volume_level(self) -> float | None:
        return self._data.get("volume")

    @property
    def shuffle(self) -> bool | None:
        return self._data.get("shuffle")

    @property
    def repeat(self) -> RepeatMode | None:
        return REPEAT_TO_HA.get(self._data.get("repeat"))

    @property
    def media_content_id(self) -> str | None:
        return self._track.get("id")

    @property
    def media_title(self) -> str | None:
        return self._track.get("title")

    @property
    def media_artist(self) -> str | None:
        return self._track.get("artist")

    @property
    def media_album_name(self) -> str | None:
        return self._track.get("album")

    @property
    def media_duration(self) -> int | None:
        return self._track.get("duration_sec")

    @property
    def media_position(self) -> float | None:
        return self._data.get("position_sec") if self._track else None

    @property
    def media_position_updated_at(self) -> datetime | None:
        return self.coordinator.received_at if self.media_position is not None else None

    @property
    def source(self) -> str | None:
        active = self._data.get("active_device") or {}
        return active.get("name")

    @property
    def source_list(self) -> list[str]:
        names: list[str] = []
        for dev in self._devices:
            name = dev.get("name")
            if name and name not in names:
                names.append(name)
        return names

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        active = self._data.get("active_device") or {}
        return {
            "room": self._data.get("room"),
            "active_device_kind": active.get("kind"),
            "album_id": self._track.get("album_id"),
            "artist_id": self._track.get("artist_id"),
        }

    # ---- cover art (fetched with the bearer token, proxied by HA) ------
    @property
    def media_image_hash(self) -> str | None:
        if self._track.get("id") and self._track.get("cover_url"):
            return str(self._track["id"])
        return None

    async def async_get_media_image(self) -> tuple[bytes | None, str | None]:
        return await self.coordinator.client.get_cover(self._track.get("id"))

    # ---- commands ------------------------------------------------------
    async def _send(self, action: str, body: dict[str, Any] | None = None) -> None:
        await self.coordinator.async_command(action, body)

    async def async_media_play(self) -> None:
        await self._send("play")

    async def async_media_pause(self) -> None:
        await self._send("pause")

    async def async_media_play_pause(self) -> None:
        await self._send("toggle")

    async def async_media_next_track(self) -> None:
        await self._send("next")

    async def async_media_previous_track(self) -> None:
        await self._send("prev")

    async def async_media_seek(self, position: float) -> None:
        await self._send("seek", {"positionSec": position})

    async def async_set_volume_level(self, volume: float) -> None:
        await self._send("volume", {"volume": round(max(0.0, min(1.0, volume)), 3)})

    async def async_volume_up(self) -> None:
        await self.async_set_volume_level((self.volume_level or 0) + 0.05)

    async def async_volume_down(self) -> None:
        await self.async_set_volume_level((self.volume_level or 0) - 0.05)

    async def async_set_shuffle(self, shuffle: bool) -> None:
        await self._send("shuffle", {"value": shuffle})

    async def async_set_repeat(self, repeat: RepeatMode) -> None:
        await self._send("repeat", {"value": REPEAT_FROM_HA[repeat]})

    async def async_select_source(self, source: str) -> None:
        await self.coordinator.async_transfer(source)

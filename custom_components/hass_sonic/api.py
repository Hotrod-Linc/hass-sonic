"""Small async client for the Psysonic Hub REST API (docs/API.md)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
import json
from typing import Any

import aiohttp

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)
# The hub sends a ": ping" comment every 20 s, so a 60 s read gap means the stream is dead.
STREAM_TIMEOUT = aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=60)


class HubError(Exception):
    """Error returned by the hub, or a connection problem."""

    def __init__(self, code: str, status: int | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.status = status


class HubAuthError(HubError):
    """The token was rejected (401/403)."""


class HubClient:
    """Talks to one Psysonic Hub."""

    def __init__(self, session: aiohttp.ClientSession, url: str, token: str) -> None:
        self._session = session
        self.url = url.rstrip("/")
        self._token = token

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    @staticmethod
    def _raise_for(status: int, data: Any) -> None:
        code = data.get("error") if isinstance(data, dict) else None
        code = code or f"http_{status}"
        if status in (401, 403):
            raise HubAuthError(code, status)
        raise HubError(code, status)

    async def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                f"{self.url}{path}",
                headers=self._headers,
                json=body,
                timeout=REQUEST_TIMEOUT,
            ) as resp:
                text = await resp.text()
                try:
                    data = json.loads(text) if text else {}
                except ValueError:
                    data = {}
                if resp.status >= 400:
                    self._raise_for(resp.status, data)
                return data
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise HubError("cannot_connect") from err

    async def get_state(self) -> dict[str, Any]:
        """GET /api/state (default room)."""
        return await self._request("GET", "/api/state")

    async def command(self, action: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        """POST /api/<action>, e.g. play, pause, next, seek, volume, transfer."""
        return await self._request("POST", f"/api/{action}", body)

    async def get_cover(self, track_id: str | None) -> tuple[bytes | None, str | None]:
        """GET /api/cover for the current track. Returns (bytes, content_type) or (None, None)."""
        params = {"track": track_id} if track_id else None
        try:
            async with self._session.get(
                f"{self.url}/api/cover",
                headers=self._headers,
                params=params,
                timeout=REQUEST_TIMEOUT,
            ) as resp:
                if resp.status != 200:
                    return None, None
                return await resp.read(), resp.content_type
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None, None

    async def iter_events(self) -> AsyncIterator[tuple[str, dict[str, Any]]]:
        """Yield (event_name, data) from the /api/events Server-Sent Events stream."""
        headers = {**self._headers, "Accept": "text/event-stream"}
        try:
            async with self._session.get(
                f"{self.url}/api/events", headers=headers, timeout=STREAM_TIMEOUT
            ) as resp:
                if resp.status >= 400:
                    try:
                        data = await resp.json(content_type=None)
                    except ValueError:
                        data = {}
                    self._raise_for(resp.status, data)

                event = "message"
                data_lines: list[str] = []
                async for raw in resp.content:
                    line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
                    if not line:
                        if data_lines:
                            try:
                                payload = json.loads("\n".join(data_lines))
                            except ValueError:
                                payload = None
                            if isinstance(payload, dict):
                                yield event, payload
                        event, data_lines = "message", []
                        continue
                    if line.startswith(":"):
                        continue  # comment / keep-alive ping
                    field, _, value = line.partition(":")
                    if value.startswith(" "):
                        value = value[1:]
                    if field == "event":
                        event = value
                    elif field == "data":
                        data_lines.append(value)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise HubError("cannot_connect") from err

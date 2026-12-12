"""Config flow for Psysonic Hub."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HubAuthError, HubClient, HubError
from .const import CONF_API_TOKEN, CONF_URL, DEFAULT_URL, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_URL, default=DEFAULT_URL): str,
        vol.Required(CONF_API_TOKEN): str,
    }
)


class HassSonicConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Psysonic Hub."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = user_input[CONF_URL].strip().rstrip("/")
            token = user_input[CONF_API_TOKEN].strip()
            await self.async_set_unique_id(url)
            self._abort_if_unique_id_configured()

            client = HubClient(async_get_clientsession(self.hass), url, token)
            try:
                await client.get_state()
            except HubAuthError:
                errors["base"] = "invalid_auth"
            except HubError as err:
                if err.status != 404:  # 404 = no room yet, but the hub answered
                    errors["base"] = "cannot_connect"
            if not errors:
                return self.async_create_entry(
                    title="HASS-Sonic Hub", data={CONF_URL: url, CONF_API_TOKEN: token}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(STEP_USER_SCHEMA, user_input),
            errors=errors,
        )

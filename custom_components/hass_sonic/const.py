"""Constants for HASS-Sonic, a community integration for Psysonic Hub."""

DOMAIN = "hass_sonic"

CONF_URL = "url"
CONF_API_TOKEN = "api_token"

DEFAULT_URL = "http://hub.local:5533"

# Fallback poll interval (seconds). Live updates come from /api/events.
POLL_INTERVAL = 30

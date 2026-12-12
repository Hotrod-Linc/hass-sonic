# Changelog

## 0.5.0
- New installs name the device **HASS-Sonic Hub** instead of "Psysonic Hub", so entity IDs now start with `hass_sonic_hub` (e.g. `media_player.hass_sonic_hub`). Existing installs keep their current name and entity IDs.

## 0.4.0
- First public release as **HASS-Sonic**, a community integration for Psysonic Hub (domain `hass_sonic`).
- Original HASS-Sonic icon and logo in `brand/` (shown in Home Assistant 2026.3+).
- Media player, sensors (now playing, active device, room, connected devices), binary sensors (playing, hub connected, per-device online), shuffle switch, repeat and output-device selects.
- Live updates over the hub's event stream, with polling as a fallback.

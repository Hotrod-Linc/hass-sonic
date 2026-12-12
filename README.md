<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/hass_sonic/brand/dark_logo@2x.png">
    <img alt="HASS-Sonic" src="custom_components/hass_sonic/brand/logo@2x.png" height="96">
  </picture>
</p>

<p align="center"><b>A community Home Assistant integration for <a href="https://github.com/Psysonic/psysonic-hub">Psysonic Hub</a></b></p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Hotrod-Linc&repository=hass-sonic&category=integration"><img alt="Marketplace: custom repository" src="https://img.shields.io/badge/Marketplace-custom%20repository-orange.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
</p>

> [!IMPORTANT]
> **HASS-Sonic is an independent, community-made project. It is not affiliated with, endorsed by, or supported by the Psysonic project or its maintainers.**
> "Psysonic" and the Psysonic logos are trademarks of the Psysonic project maintainers. This project uses the name only to say which software it works with. It contains no Psysonic code or artwork. Please report problems with this integration [here](https://github.com/Hotrod-Linc/hass-sonic/issues), not to the Psysonic project.  

>[!WARNING]
**HASS-Sonic was built with Claude. I am not a Developer, as such this code it provided as is with no warranty or guarantee.**
Everything this integration does can be done by hand with the documentation provided by the PsySonic developers, I just wanted a nice put together package for my Home Assistant Instance. I may from time to time add more features depending on the API from PsySonic-Hub, but otherwise I consider this feature complete, and if you have suggestions on improvements I would recommend forking the project.

HASS-Sonic connects Home Assistant to a self-hosted **Psysonic Hub** through the hub's public [REST API](https://github.com/Psysonic/psysonic-hub/blob/main/docs/API.md). You can see what's playing on your Psysonic players, control them, and move playback between devices from dashboards and automations.

Install it in one click from the Home Assistant **Marketplace** (formerly HACS), which is built into Home Assistant 2026.11 and newer.

## Features

- **Media player** with title, artist, album, cover art and a progress bar. Supports play/pause, next/previous, seek, volume, shuffle and repeat. Its **Source** list shows your Psysonic devices; picking one moves playback there.
- **Live updates** from the hub's event stream. If the stream drops, it falls back to polling every 30 seconds and keeps reconnecting.
- **Sensors and controls** for automations (see the table below).
- Configured entirely through the UI. No YAML needed.

## Requirements

- Home Assistant **2026.11** or newer to install from the Marketplace. Manual installs work on **2025.2** or newer, but the icon and logo only appear on **2026.3** or newer.
- A running Psysonic Hub, plus its full-control `API_TOKEN`. The read-only token and device tokens can't send commands.

## Installation

### Marketplace (recommended)

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Hotrod-Linc&repository=hass-sonic&category=integration)

Click the button above. Home Assistant asks whether to add HASS-Sonic to the Marketplace, then opens its page. Click **Install**.

To add it by hand instead:

1. Go to **Settings → Marketplace** and select **Add from link**.
2. Enter `https://github.com/Hotrod-Linc/hass-sonic` with the type **Integration**.
3. Open **HASS-Sonic** and click **Install**.

HASS-Sonic isn't in the Marketplace catalog, so Home Assistant adds it as a custom repository. Custom repositories need a connected GitHub account, and Home Assistant asks you to connect one the first time.

### Manual
1. Copy `custom_components/hass_sonic` into your `/config/custom_components/` folder.
2. Restart Home Assistant.

## Setup

[![Open your Home Assistant instance and start setting up HASS-Sonic.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=hass_sonic)

Click the button above, or go to **Settings → Devices & services → Add integration → HASS-Sonic**, and enter:

| Field | Example |
|---|---|
| Hub URL | `http://192.168.1.50:5533` |
| API token | the hub's `API_TOKEN` |

You don't need to set `HUB_PUBLIC_URL`. Home Assistant fetches cover art with the token and proxies it to your dashboards.

## Entities

Entity IDs below assume the default device name, *HASS-Sonic Hub*.

| Entity | What it shows / does |
|---|---|
| `media_player.hass_sonic_hub` | Full player with cover art; Source = output device |
| `binary_sensor.hass_sonic_hub_playing` | On while music plays |
| `binary_sensor.hass_sonic_hub_hub_connected` | Diagnostic: the live event stream is up |
| `binary_sensor.hass_sonic_hub_<device>_online` | One per player, added automatically the first time it connects; off while it's disconnected |
| `sensor.hass_sonic_hub_now_playing` | "Artist – Title" (attributes: title, artist, album, IDs, duration) |
| `sensor.hass_sonic_hub_active_device` | The device that's playing (attributes: device_id, kind) |
| `sensor.hass_sonic_hub_room` | Current music server/account (attributes: room_id, rooms) |
| `sensor.hass_sonic_hub_connected_devices` | Number of players (attribute: devices) |
| `switch.hass_sonic_hub_shuffle` | Shuffle on/off |
| `select.hass_sonic_hub_repeat` | off / all / one |
| `select.hass_sonic_hub_output_device` | Pick a device to move playback to it |

Per-device sensors stay after a device disconnects. If you retire a device, delete its sensor from the device page.

## Example automation

```yaml
- alias: Pause music when the doorbell rings
  triggers:
    - trigger: state
      entity_id: binary_sensor.doorbell
      to: "on"
  conditions:
    - condition: state
      entity_id: binary_sensor.hass_sonic_hub_playing
      state: "on"
  actions:
    - action: media_player.media_pause
      target:
        entity_id: media_player.hass_sonic_hub
```

## Known limits

- The integration follows the hub's **default room**, which is wherever playback last started.
- The hub won't let you set volume on phones and TVs. Home Assistant shows an error if you try.
- There's no browsing or "play this track" (`play_media`), because the hub API doesn't offer it.
- Music Assistant can't use this as an output player, for the same reason.

## Development

```sh
pip install -r requirements_test.txt
pytest
```

The tests run the integration inside Home Assistant against a mock hub.

## License

HASS-Sonic is released under the [MIT License](LICENSE).
Copyright © 2026 Hotrod-Linc.

The HASS-Sonic name, icon and logo are original to this project. All other trademarks belong to their respective owners.

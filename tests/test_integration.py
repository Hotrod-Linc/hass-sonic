import asyncio, json
from aiohttp import web
import pytest
from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntryState
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from custom_components.hass_sonic.const import DOMAIN

STATE={"room":"r1","rooms":[{"id":"r1","name":"Navidrome · lincoln"}],
 "active_device":{"id":"d1","name":"Laptop","kind":"desktop"},
 "playing":True,"position_sec":12.5,"volume":0.4,"shuffle":False,"repeat":"all",
 "track":{"id":"t1","title":"Song","artist":"A","album":"B","album_id":"al1","artist_id":"ar1","duration_sec":200,"cover_url":"/api/cover"},
 "devices":[{"id":"d1","name":"Laptop","kind":"desktop","active":True,"room":"r1"},
            {"id":"d2","name":"Phone","kind":"phone","active":False,"room":"r1"}]}

@pytest.fixture
async def hub(socket_enabled, aiohttp_server):
    posts=[]; push=asyncio.Queue()
    async def state(req): return web.json_response(STATE)
    async def cmd(req):
        a=req.match_info["a"]; posts.append((a, await req.json() if req.can_read_body else None))
        if a=="volume": return web.json_response({"error":"volume_on_device"},status=409)
        return web.json_response({"ok":True})
    async def events(req):
        r=web.StreamResponse(headers={"Content-Type":"text/event-stream"}); await r.prepare(req)
        await r.write(b"event: state\ndata: "+json.dumps(STATE).encode()+b"\n\n")
        while True:
            d=await push.get()
            if d is None: return r
            await r.write(b"event: state\ndata: "+json.dumps(d).encode()+b"\n\n")
    app=web.Application(); app.router.add_get("/api/state",state); app.router.add_post("/api/{a}",cmd)
    app.router.add_get("/api/events",events)
    srv=await aiohttp_server(app); srv.posts=posts; srv.push=push; return srv

async def settle(hass):
    for _ in range(5):
        await asyncio.sleep(0.05); await hass.async_block_till_done()

async def test_everything(hass: HomeAssistant, hub):
    url=f"http://{hub.host}:{hub.port}"
    r=await hass.config_entries.flow.async_init(DOMAIN, context={"source":config_entries.SOURCE_USER})
    r=await hass.config_entries.flow.async_configure(r["flow_id"],{"url":url,"api_token":"x"})
    assert r["type"]==FlowResultType.CREATE_ENTRY
    await settle(hass)
    S=lambda e: hass.states.get(e)
    for e in sorted(hass.states.async_entity_ids()):
        st=S(e); print(e, "=", st.state, {k:v for k,v in st.attributes.items() if k not in ("friendly_name","icon","supported_features","entity_picture")})
    assert S("binary_sensor.hass_sonic_hub_playing").state=="on"
    assert S("binary_sensor.hass_sonic_hub_hub_connected").state=="on"
    assert S("binary_sensor.hass_sonic_hub_laptop_online").state=="on"
    assert S("binary_sensor.hass_sonic_hub_phone_online").state=="on"
    assert S("sensor.hass_sonic_hub_now_playing").state=="A – Song"
    assert S("sensor.hass_sonic_hub_active_device").state=="Laptop"
    assert S("sensor.hass_sonic_hub_room").state=="Navidrome · lincoln"
    assert S("sensor.hass_sonic_hub_connected_devices").state=="2"
    assert S("switch.hass_sonic_hub_shuffle").state=="off"
    assert S("select.hass_sonic_hub_repeat").state=="all"
    assert S("select.hass_sonic_hub_output_device").state=="Laptop"

    # Controls
    await hass.services.async_call("switch","turn_on",{"entity_id":"switch.hass_sonic_hub_shuffle"},blocking=True)
    await hass.services.async_call("select","select_option",{"entity_id":"select.hass_sonic_hub_repeat","option":"one"},blocking=True)
    await hass.services.async_call("select","select_option",{"entity_id":"select.hass_sonic_hub_output_device","option":"Phone"},blocking=True)
    with pytest.raises(HomeAssistantError, match="only be changed on the device"):
        await hass.services.async_call("media_player","volume_set",{"entity_id":"media_player.hass_sonic_hub","volume_level":0.5},blocking=True)
    print(hub.posts)
    assert ("shuffle",{"value":True}) in hub.posts and ("repeat",{"value":"one"}) in hub.posts and ("transfer",{"device":"d2"}) in hub.posts

    # Live update: phone leaves, a TV appears, playback stops
    new={**STATE,"playing":False,"active_device":{"id":"d3","name":"TV","kind":"tv"},
         "devices":[STATE["devices"][0],{"id":"d3","name":"TV","kind":"tv"}]}
    await hub.push.put(new); await settle(hass)
    assert S("binary_sensor.hass_sonic_hub_playing").state=="off"
    assert S("binary_sensor.hass_sonic_hub_phone_online").state=="off"
    assert S("binary_sensor.hass_sonic_hub_tv_online").state=="on"
    assert S("select.hass_sonic_hub_output_device").attributes["options"]==["Laptop","TV"]
    assert S("sensor.hass_sonic_hub_active_device").state=="TV"

    # Stream drops -> hub connected goes off
    await hub.push.put(None); await settle(hass)
    assert S("binary_sensor.hass_sonic_hub_hub_connected").state=="off"

    entry=hass.config_entries.async_entries(DOMAIN)[0]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state==ConfigEntryState.NOT_LOADED

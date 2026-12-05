"""Web API, live map and the bot settings page. Runs the bots in the same process."""
from __future__ import annotations

import asyncio
import logging
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from meshcore import MeshCore
from pydantic import BaseModel

from . import auth
from . import config as config_mod
from .bots import TYPES, render, values
from . import __version__
from .db import Store
from .i18n import LANGS, lang, set_lang, tr
from .manager import Manager
from . import relay as relay_mod

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("meshbot")

cfg = config_mod.load()
store = Store(cfg.db_path)
set_lang(store.get("lang"))
clients: set[WebSocket] = set()


async def broadcast(msg: dict) -> None:
    for ws in list(clients):
        try:
            await ws.send_json(msg)
        except Exception:
            clients.discard(ws)


manager = Manager(cfg, store, broadcast)


@asynccontextmanager
async def lifespan(app: FastAPI):
    manager.migrate()
    await manager.sync()
    yield
    await manager.shutdown()


app = FastAPI(title="MeshBot", lifespan=lifespan)
app.mount("/brand", StaticFiles(directory=STATIC / "brand"), name="brand")   # logo and icons: public, no data


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return FileResponse(STATIC / "brand" / "favicon.ico")

# Everything is behind the password: positions are personal data. These paths are the only open ones.
OPEN_API = ("/api/auth", "/api/setup/state")


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and not path.startswith(OPEN_API):
        if not auth.valid_token(store, request.cookies.get(auth.COOKIE)):
            return JSONResponse({"detail": tr("autentificare necesară", "login required")}, status_code=401)
    return await call_next(request)


def _html(file: str) -> HTMLResponse:
    """The page, in the install's language: the scripts read it from <html lang>."""
    html = (STATIC / file).read_text(encoding="utf-8").replace('<html lang="ro">', f'<html lang="{lang()}">', 1)
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


def _page(request: Request, file: str, here: str):
    if not auth.has_password(store):
        return RedirectResponse("/setup")
    if not auth.valid_token(store, request.cookies.get(auth.COOKIE)) and file != "bot.html":
        return RedirectResponse(f"/boti?next={here}")
    if not store.get("setup_done") and file != "bot.html":    # the login lives on bot.html: never loop
        return RedirectResponse("/setup")
    return _html(file)


# ==== map ===================================================================================
@app.get("/")
async def index(request: Request):
    return _page(request, "index.html", "/")


@app.get("/boti")
async def bots_page(request: Request):
    return _page(request, "bot.html", "/boti")


@app.get("/setup")
async def setup_page(request: Request):
    if store.get("setup_done") and auth.has_password(store):
        return RedirectResponse("/")
    return _html("setup.html")


@app.get("/api/state")
async def state():
    members = []
    for m in store.members():
        node = store.node(m["pubkey"]) or {}
        members.append({**m, "name": node.get("name"), "position": store.last_position(m["pubkey"])})
    nodes = [n for n in store.nodes() if n.get("lat") is not None]
    return {"status": manager.status(), "home": manager.home(), "members": members,
            "nodes": nodes, "log": store.recent_log(40)}


@app.get("/api/contacts")
async def contacts():
    """Every node the radios know, for picking members and admins."""
    return sorted(store.nodes(), key=lambda n: (n.get("type") != 1, (n.get("name") or "").lower()))


@app.get("/api/track/{pubkey}")
async def track(pubkey: str, hours: float = 24):
    return store.track(pubkey, int(time.time() - hours * 3600))


class NewMember(BaseModel):
    pubkey: str
    label: str
    color: str = "#e4572e"


@app.post("/api/members")
async def add_member(m: NewMember):
    key = m.pubkey.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", key):
        raise HTTPException(400, tr("cheia publică trebuie să aibă 64 de caractere", "the public key must be 64 characters"))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", m.color):
        raise HTTPException(400, tr("culoarea trebuie să arate ca #e4572e", "the colour must look like #e4572e"))
    store.add_member(key, m.label.strip()[:32] or key[:8], m.color)
    manager.poll_now()
    await broadcast({"type": "members"})
    return {"ok": True}


@app.delete("/api/members/{pubkey}")
async def remove_member(pubkey: str):
    store.remove_member(pubkey.lower())
    await broadcast({"type": "members"})
    return {"ok": True}


@app.post("/api/poll")
async def poll_now():
    manager.poll_now()
    return {"ok": True}


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    if not auth.valid_token(store, websocket.cookies.get(auth.COOKIE)):
        await websocket.close(code=4401)
        return
    await websocket.accept()
    clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()   # keeps the socket open; the page sends nothing important
    except WebSocketDisconnect:
        clients.discard(websocket)


# ==== password ==============================================================================
class Password(BaseModel):
    password: str
    old: str | None = None
    lang: str | None = None         # first run only: the language picked in the setup guide


def require_login(request: Request) -> None:
    if not auth.valid_token(store, request.cookies.get(auth.COOKIE)):
        raise HTTPException(401, tr("autentificare necesară", "login required"))


def _login(response: Response) -> None:
    response.set_cookie(auth.COOKIE, auth.make_token(store), max_age=auth.SESSION_S,
                        httponly=True, samesite="strict")


def _strong(pw: str) -> None:
    if len(pw) < 8:
        raise HTTPException(400, tr("parola trebuie să aibă cel puțin 8 caractere", "the password needs at least 8 characters"))


@app.get("/api/auth")
async def auth_state(request: Request):
    return {"has_password": auth.has_password(store),
            "logged_in": auth.valid_token(store, request.cookies.get(auth.COOKIE))}


@app.post("/api/auth/setup")
async def auth_setup(body: Password, response: Response):
    if auth.has_password(store):
        raise HTTPException(409, tr("parola e deja setată", "the password is already set"))
    _strong(body.password)
    if body.lang in LANGS:
        store.put("lang", set_lang(body.lang))
    auth.set_password(store, body.password)
    _login(response)
    return {"ok": True}


@app.post("/api/auth/login")
async def auth_login(body: Password, response: Response):
    if not auth.check_password(store, body.password):
        await asyncio.sleep(1.5)                     # slows down guessing
        raise HTTPException(401, tr("parolă greșită", "wrong password"))
    _login(response)
    return {"ok": True}


@app.post("/api/auth/logout")
async def auth_logout(response: Response):
    response.delete_cookie(auth.COOKIE)
    return {"ok": True}


@app.post("/api/auth/password", dependencies=[Depends(require_login)])
async def auth_change(body: Password, response: Response):
    if not auth.check_password(store, body.old or ""):
        await asyncio.sleep(1.5)
        raise HTTPException(401, tr("parola actuală e greșită", "the current password is wrong"))
    _strong(body.password)
    auth.set_password(store, body.password)
    _login(response)
    return {"ok": True}


# ==== bots and radios =======================================================================
admin = dict(dependencies=[Depends(require_login)])


def _serial_ports() -> list[dict]:
    try:
        from serial.tools import list_ports
        return [{"port": p.device, "desc": p.description} for p in list_ports.comports()]
    except Exception:
        return []


@app.get("/api/admin/overview", **admin)
async def overview():
    running = {b.id: b for b in manager.running_bots()}
    devices = []
    for d in store.devices():
        devices.append({**d, "status": manager.link_status(d["id"])})
    bots = []
    for b in store.bots():
        rb = running.get(b["id"])
        bots.append({**b, "label": TYPES[b["type"]].label() if b["type"] in TYPES else b["type"],
                     "running": bool(rb and (rb.link is None or rb.link.connected))})
    admins = [{"pubkey": k, "name": (store.node(k) or {}).get("name")} for k in manager.admins()]
    types = [{"type": t, "label": c.label(), "blurb": c.blurb(), "defaults": c.defaults()} for t, c in TYPES.items()]
    return {"lang": lang(), "types": types, "devices": devices, "bots": bots, "admins": admins, "serial_ports": _serial_ports(),
            "members": [{"pubkey": m["pubkey"], "label": m["label"], "color": m["color"]} for m in store.members()]}


class DeviceIn(BaseModel):
    id: int | None = None
    name: str
    transport: str
    serial_port: str | None = None
    tcp_host: str | None = None
    tcp_port: int | None = 5000


def _device_row(d: DeviceIn) -> dict:
    """Checks a radio from the page and returns the row to store."""
    name = d.name.strip()[:24]
    if not name:
        raise HTTPException(400, tr("dă-i un nume radioului", "give the radio a name"))
    row = {"id": d.id, "name": name, "transport": d.transport}
    if d.transport == "serial":
        port = (d.serial_port or "").strip()
        if not re.fullmatch(r"(COM\d{1,3}|/dev/[\w./-]+)", port, re.I):
            raise HTTPException(400, tr("portul arată ca COM4 sau /dev/ttyUSB0", "the port looks like COM4 or /dev/ttyUSB0"))
        clash = [x for x in store.devices() if x["transport"] == "serial" and x["serial_port"].upper() == port.upper()
                 and x["id"] != d.id]
        if clash:
            raise HTTPException(409, tr(f"portul {port} e deja folosit de ", f"port {port} is already used by ") + clash[0]["name"])
        row.update(serial_port=port, tcp_host=None, tcp_port=None)
    elif d.transport == "tcp":
        host = (d.tcp_host or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", host):
            raise HTTPException(400, tr("adresa arată ca 192.168.1.50 sau meshradio.local", "the address looks like 192.168.1.50 or meshradio.local"))
        if not d.tcp_port or not 1 <= d.tcp_port <= 65535:
            raise HTTPException(400, tr("port între 1 și 65535", "port between 1 and 65535"))
        row.update(serial_port=None, tcp_host=host, tcp_port=d.tcp_port)
    else:
        raise HTTPException(400, tr("conexiunea e USB (serial) sau WiFi (tcp)", "the connection is USB (serial) or WiFi (tcp)"))
    if d.id and not store.device(d.id):
        raise HTTPException(404, tr("radioul nu mai există", "the radio no longer exists"))
    return row


@app.post("/api/admin/devices", **admin)
async def save_device(d: DeviceIn):
    did = store.save_device(_device_row(d))
    await manager.sync()
    return {"ok": True, "id": did}


@app.delete("/api/admin/devices/{did}", **admin)
async def delete_device(did: int):
    store.delete_device(did)
    await manager.sync()
    return {"ok": True}


def _link(did: int):
    link = manager.links.get(did)
    if not link or not link.connected:
        raise HTTPException(409, tr("radioul nu e conectat; pornește un bot pe el și așteaptă să se conecteze", "the radio is not connected; start a bot on it and wait for it to connect"))
    return link


@app.get("/api/admin/devices/{did}/channels", **admin)
async def device_channels(did: int):
    link = manager.links.get(did)
    if not link or not link.connected:
        return {"connected": False, "channels": []}
    chans = await link.channels()
    bots = store.bots()
    out = [{**c, "listeners": [b["name"] for b in bots if b["device_id"] == did and c["idx"] in (b["settings"].get("channels") or [])]}
           for c in chans]
    return {"connected": True, "channels": out, "radio": link.self_info.get("name"),
            "pubkey": link.self_info.get("public_key")}


class ChannelIn(BaseModel):
    name: str
    key: str | None = None          # hex, 32 characters; empty = a new random private key


@app.post("/api/admin/devices/{did}/channels", **admin)
async def add_channel(did: int, c: ChannelIn):
    link = _link(did)
    name = c.name.strip()
    if not 1 <= len(name.encode()) <= 31:
        raise HTTPException(400, tr("numele canalului are între 1 și 31 de caractere", "the channel name has 1 to 31 characters"))
    secret = None
    if c.key and not name.startswith("#"):
        key = re.sub(r"[\s:-]", "", c.key).lower()
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            raise HTTPException(400, tr("cheia are 32 de caractere hexazecimale (0-9, a-f)", "the key is 32 hex characters (0-9, a-f)"))
        secret = bytes.fromhex(key)
    try:
        return await link.add_channel(name, secret)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@app.get("/api/admin/devices/{did}/channels/{idx}/key", **admin)
async def channel_key(did: int, idx: int):
    key = _link(did).channel_key(idx)
    if not key:
        raise HTTPException(404, tr("canalul nu e privat sau nu există", "the channel is not private or does not exist"))
    return {"key": key}


@app.delete("/api/admin/devices/{did}/channels/{idx}", **admin)
async def delete_channel(did: int, idx: int):
    link = _link(did)
    try:
        await link.remove_channel(idx)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    for b in store.bots():                              # bots stop listening on a channel that is gone
        if b["device_id"] == did and idx in (b["settings"].get("channels") or []):
            b["settings"]["channels"] = [x for x in b["settings"]["channels"] if x != idx]
            store.save_bot(b)
    await manager.sync()
    return {"ok": True}


@app.post("/api/admin/devices/{did}/advert", **admin)
async def device_advert(did: int):
    if not await _link(did).advert():
        raise HTTPException(502, tr("radioul nu a trimis advertul", "the radio did not send the advert"))
    return {"ok": True}


class BotIn(BaseModel):
    id: int | None = None
    name: str
    type: str
    device_id: int | None = None
    enabled: bool = True
    settings: dict = {}


@app.post("/api/admin/bots", **admin)
async def save_bot(b: BotIn):
    if b.type not in TYPES:
        raise HTTPException(400, tr("tip de bot necunoscut", "unknown bot type"))
    name = b.name.strip()[:24]
    if not name:
        raise HTTPException(400, tr("dă-i un nume botului", "give the bot a name"))
    if b.device_id is not None and not store.device(b.device_id):
        raise HTTPException(400, tr("radioul ales nu există", "the chosen radio does not exist"))
    if b.id and not store.bot(b.id):
        raise HTTPException(404, tr("botul nu mai există", "the bot no longer exists"))
    bid = store.save_bot({"id": b.id, "name": name, "type": b.type, "device_id": b.device_id,
                          "enabled": b.enabled, "settings": TYPES[b.type].clean(b.settings)})
    await manager.sync()
    return {"ok": True, "id": bid, "bot": store.bot(bid)}


@app.delete("/api/admin/bots/{bid}", **admin)
async def delete_bot(bid: int):
    store.delete_bot(bid)
    await manager.sync()
    return {"ok": True}


class Preview(BaseModel):
    type: str
    name: str = "bot"
    settings: dict = {}


@app.post("/api/admin/preview", **admin)
async def preview(p: Preview):
    """What a bot would send, filled with today's data. Nothing goes on the air."""
    if p.type not in TYPES:
        raise HTTPException(400, tr("tip de bot necunoscut", "unknown bot type"))
    s = TYPES[p.type].clean(p.settings)
    now = datetime.now()
    members = store.members()
    sample = tr("Ana", "Sam")
    vals = values(now, len(members), sum(1 for m in members if store.last_position(m["pubkey"])),
                  manager.where_summary(), p.name, nume=sample, snr="9.5")
    first = members[0]["label"] if members else sample
    out = []
    if p.type == "locator":
        out = [{"when": "!ping", "k": "ping", "text": tr("pong · direct, fără repetoare · SNR 9.5", "pong · direct, no repeaters · SNR 9.5")},
               {"when": tr("!unde", "!where"), "k": "unde", "text": vals["unde"]},
               {"when": tr("!acum", "!now"), "k": "acum", "text": tr("ok, îi caut acum pe toți", "ok, looking for everyone now")}]
        out = [{"when": o["when"], "text": o["text"]} for o in out if s.get("cmd_" + o["k"])]
    elif p.type == "assistant":
        out = [{"when": "!" + c["word"], "text": render(c["reply"], vals)[:140]} for c in s["commands"]]
    elif p.type == "sentinel":
        v = values(now, vals["membri"], vals["pe_harta"], vals["unde"], p.name, membru=first, zona=s["zone_name"],
                   minute=s["silent_min"])
        if s["silent_min"]:
            out.append({"when": tr("tăcere", "silence"), "text": render(s["msg_silent"], v)[:140]})
        if s["zone_on"]:
            if s["zone_when"] in ("intrare", "ambele"):
                out.append({"when": tr("intrare", "enter"), "text": render(s["msg_enter"], v)[:140]})
            if s["zone_when"] in ("iesire", "ambele"):
                out.append({"when": tr("ieșire", "exit"), "text": render(s["msg_exit"], v)[:140]})
    elif p.type == "relay":
        names = {}
        for link in manager.links.values():
            names.update({c["idx"]: c["name"] for c in (link._channels or [])})
        out = relay_mod.preview(s, store.bots(), names, sample, vals["unde"])
    elif p.type == "schedule":
        out = [{"when": s["time"], "text": render(s["text"], vals)[:140]}]
        nxt = None
        hh, mm = map(int, s["time"].split(":"))
        for add in range(8):
            day = (now + timedelta(days=add)).replace(hour=hh, minute=mm, second=0, microsecond=0)
            if day > now and day.weekday() in s["days"]:
                nxt = day
                break
        days = (["luni", "marți", "miercuri", "joi", "vineri", "sâmbătă", "duminică"] if lang() == "ro" else
                ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
        when = tr("{d} {n:%d.%m}, ora {n:%H:%M}", "{d} {n:%d.%m}, at {n:%H:%M}")
        return {"messages": out, "next": when.format(d=days[nxt.weekday()], n=nxt) if nxt else None}
    return {"messages": out}


class RelayTest(BaseModel):
    settings: dict = {}


@app.post("/api/admin/relay/test", **admin)
async def relay_test(body: RelayTest):
    """Sends one message to the chat with the settings on the page, saved or not. Nothing goes on the air."""
    s = relay_mod.Relay.clean(body.settings)
    err = await asyncio.to_thread(relay_mod.deliver, s, tr("MeshBot: test reușit, releul funcționează.",
                                                           "MeshBot: test passed, the relay works."))
    if err:
        raise HTTPException(502, err)
    return {"ok": True}


class TokenIn(BaseModel):
    token: str


@app.post("/api/admin/relay/chats", **admin)
async def relay_chats(body: TokenIn):
    """The chats that wrote to the Telegram bot lately, so the chat ID can be picked instead of looked up."""
    token = body.token.strip()
    if not relay_mod.TG_TOKEN.fullmatch(token):
        raise HTTPException(400, tr("tokenul arată ca 123456789:ABC…, de la @BotFather", "the token looks like 123456789:ABC…, from @BotFather"))
    try:
        return {"chats": await asyncio.to_thread(relay_mod.telegram_chats, token)}
    except Exception as exc:
        raise HTTPException(502, relay_mod._error(exc))


class Admins(BaseModel):
    pubkeys: list[str]


@app.post("/api/admin/admins", **admin)
async def save_admins(body: Admins):
    keys = sorted({k.strip().lower() for k in body.pubkeys if re.fullmatch(r"[0-9a-fA-F]{64}", k.strip())})
    store.put("admins", keys)
    return {"ok": True}


class LangIn(BaseModel):
    lang: str


@app.post("/api/admin/lang", **admin)
async def save_lang(body: LangIn):
    """Pages, log and bot replies switch together. Texts already saved in bots stay as they are."""
    if body.lang not in LANGS:
        raise HTTPException(400, "ro | en")
    store.put("lang", set_lang(body.lang))
    await manager.sync()
    return {"ok": True, "lang": lang()}


# ==== first-run guide =======================================================================
@app.get("/api/setup/state")
async def setup_state(request: Request):
    return {"has_password": auth.has_password(store), "setup_done": bool(store.get("setup_done")),
            "logged_in": auth.valid_token(store, request.cookies.get(auth.COOKIE)), "version": __version__,
            "lang": lang() if store.get("lang") else None}


@app.get("/api/setup/ports", **admin)
async def setup_ports():
    return _serial_ports()


async def _probe(row: dict) -> dict:
    """Connects to a radio for a moment and reads its name. Sends nothing on the air."""
    for link in manager.links.values():                  # already in use by a running bot: report that instead
        d = link.device
        if (d["transport"], d.get("serial_port"), d.get("tcp_host")) == (row["transport"], row.get("serial_port"), row.get("tcp_host")):
            return {"ok": link.connected, "name": link.self_info.get("name"), "error": link.error, "in_use": True}
    mc = None
    try:
        if row["transport"] == "tcp":
            mc = await asyncio.wait_for(MeshCore.create_tcp(row["tcp_host"], row["tcp_port"]), 12)
        else:
            mc = await asyncio.wait_for(MeshCore.create_serial(row["serial_port"], 115200), 12)
        if mc is None:
            return {"ok": False, "error": tr("a răspuns ceva, dar nu un radio MeshCore companion", "something answered, but not a MeshCore companion radio")}
        info = mc.self_info or {}
        lat, lon = info.get("adv_lat"), info.get("adv_lon")
        return {"ok": True, "name": info.get("name"), "lat": lat if lat or lon else None, "lon": lon if lat or lon else None}
    except asyncio.TimeoutError:
        return {"ok": False, "error": tr("niciun răspuns în 12 secunde", "no answer within 12 seconds")}
    except Exception as exc:
        msg = str(exc) or exc.__class__.__name__
        low = msg.lower()
        if "access is denied" in low or "permission" in low or "busy" in low:
            msg = tr("portul e folosit de alt program (sau nu ai drept de acces la el)", "the port is used by another program (or you have no access to it)")
        elif "filenotfound" in low or "no such file" in low or "cannot find" in low:
            msg = tr("portul nu există; e radioul conectat?", "the port does not exist; is the radio plugged in?")
        elif "refused" in low or "unreachable" in low or "timed out" in low:
            msg = tr("radioul nu răspunde la adresa asta", "the radio does not answer at this address")
        return {"ok": False, "error": msg}
    finally:
        if mc:
            try:
                await mc.disconnect()
            except Exception:
                pass


@app.post("/api/setup/test", **admin)
async def setup_test(d: DeviceIn):
    return await _probe(_device_row(d))


class Finish(BaseModel):
    device: DeviceIn | None = None
    home_lat: float | None = None
    home_lon: float | None = None


@app.post("/api/setup/finish", **admin)
async def setup_finish(f: Finish):
    did = store.save_device(_device_row(f.device)) if f.device else None
    if not any(b["type"] == "locator" for b in store.bots()):
        store.save_bot({"name": TYPES["locator"].label(), "type": "locator", "device_id": did, "enabled": True,
                        "settings": TYPES["locator"].clean({"home_lat": f.home_lat, "home_lon": f.home_lon})})
    store.put("setup_done", True)
    await manager.sync()
    return {"ok": True}

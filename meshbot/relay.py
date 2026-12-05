"""Relay: copies what happens on the mesh to a Telegram or Signal chat. One way only: nothing comes back on the air."""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
import urllib.error
import urllib.request
from typing import Any

from .bots import TYPES, BaseBot, _chans
from .i18n import tr

log = logging.getLogger("meshbot")

MAX_PER_HOUR = 60            # chat messages per relay: a busy channel must not get the account blocked
QUEUE_MAX = 100

TG_TOKEN = re.compile(r"\d{5,12}:[A-Za-z0-9_-]{30,}")
TG_CHAT = re.compile(r"-?\d{1,20}|@[A-Za-z0-9_]{5,32}")
PHONE = re.compile(r"\+\d{6,15}")
SIG_TO = re.compile(r"\+\d{6,15}|group\.[A-Za-z0-9+/=_-]{8,}")


def _post(url: str, payload: dict, timeout: float = 15) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
    try:
        return json.loads(body or b"{}")
    except ValueError:
        return {}


def _error(exc: Exception) -> str:
    """A short reason, never the URL: a Telegram URL carries the bot token."""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            detail = json.loads(exc.read() or b"{}")
            detail = detail.get("description") or detail.get("error") or ""
        except Exception:
            detail = ""
        return f"HTTP {exc.code}" + (f": {str(detail)[:120]}" if detail else "")
    if isinstance(exc, urllib.error.URLError):
        return str(exc.reason)[:120]
    return exc.__class__.__name__


def deliver(s: dict, text: str) -> str | None:
    """Sends one message. Returns None when it went through, else the reason. Blocking: call it in a thread."""
    try:
        if s["service"] == "telegram":
            if not s["tg_token"] or not s["tg_chat"]:
                return tr("lipsește tokenul sau chat ID-ul", "the token or the chat ID is missing")
            _post(f"https://api.telegram.org/bot{s['tg_token']}/sendMessage",
                  {"chat_id": s["tg_chat"], "text": text[:4000], "disable_web_page_preview": True})
        else:
            if not s["sig_url"] or not s["sig_number"] or not s["sig_to"]:
                return tr("lipsește adresa serviciului, numărul sau destinatarii", "the service address, the number or the recipients are missing")
            _post(s["sig_url"].rstrip("/") + "/v2/send", {"message": text[:4000], "number": s["sig_number"], "recipients": s["sig_to"]})
        return None
    except Exception as exc:
        return _error(exc)


def telegram_chats(token: str) -> list[dict]:
    """Chats that recently wrote to the bot: how a user finds the chat ID without any other tool."""
    data = _post(f"https://api.telegram.org/bot{token}/getUpdates", {"limit": 50, "timeout": 0})
    seen: dict[str, dict] = {}
    for u in data.get("result") or []:
        msg = u.get("message") or u.get("channel_post") or u.get("my_chat_member") or {}
        chat = msg.get("chat") or {}
        if "id" in chat:
            title = chat.get("title") or " ".join(x for x in (chat.get("first_name"), chat.get("last_name")) if x) or chat.get("username") or ""
            seen[str(chat["id"])] = {"id": str(chat["id"]), "title": title, "type": chat.get("type", "")}
    return list(seen.values())


def _map_link(lat: float, lon: float) -> str:
    return f"https://www.openstreetmap.org/?mlat={lat:.5f}&mlon={lon:.5f}#map=17/{lat:.5f}/{lon:.5f}"


class Relay(BaseBot):
    TYPE = "relay"
    LABEL = ("Releu Telegram / Signal", "Telegram / Signal relay")
    BLURB = ("Copiază pe Telegram sau Signal ce alegi tu: DM-uri, canale, poziții, mesajele altor boți.",
             "Copies what you pick to Telegram or Signal: DMs, channels, positions, other bots' messages.")
    DEFAULTS = {"service": "telegram", "tg_token": "", "tg_chat": "", "sig_url": "", "sig_number": "", "sig_to": [],
                "fwd_dm": True, "fwd_channels": [], "fwd_positions": False, "fwd_bots": [], "fwd_where": True}

    @classmethod
    def clean(cls, s: dict) -> dict:
        def ok(rx, v):
            v = str(v or "").strip()
            return v if rx.fullmatch(v) else ""
        to = s.get("sig_to") or []
        if isinstance(to, str):
            to = re.split(r"[\s,;]+", to)
        url = str(s.get("sig_url") or "").strip()
        bots = []
        for x in s.get("fwd_bots") or []:
            try:
                bots.append(int(x))
            except (TypeError, ValueError):
                pass
        return {"service": "signal" if s.get("service") == "signal" else "telegram",
                "tg_token": ok(TG_TOKEN, s.get("tg_token")), "tg_chat": ok(TG_CHAT, s.get("tg_chat")),
                "sig_url": url if re.fullmatch(r"https?://[\w.-]+(:\d{1,5})?(/[\w./-]*)?", url) else "",
                "sig_number": ok(PHONE, s.get("sig_number")),
                "sig_to": [t.strip() for t in to if SIG_TO.fullmatch(t.strip())][:10],
                "fwd_dm": bool(s.get("fwd_dm", True)), "fwd_channels": _chans(s.get("fwd_channels")),
                "fwd_positions": bool(s.get("fwd_positions")), "fwd_bots": sorted(set(bots))[:20],
                "fwd_where": bool(s.get("fwd_where", True))}

    def __init__(self, row: dict, link, manager) -> None:
        super().__init__(row, link, manager)
        self.device_id = row.get("device_id")        # DMs and channels of this radio only; None: every radio, no channels
        self._queue: asyncio.Queue[str] = asyncio.Queue(QUEUE_MAX)
        self._chat_sent: list[float] = []
        self._warned = False

    # ---- what goes to the chat ----------------------------------------------------------
    def format(self, e: dict) -> str | None:
        s, kind = self.settings, e.get("kind")
        if kind in ("dm", "channel") and self.device_id is not None and e.get("device") != self.device_id:
            return None
        if kind == "dm" and s["fwd_dm"]:
            return tr("DM de la ", "DM from ") + f"{e['name']}: {e['text']}"
        if kind == "channel" and self.device_id is not None and e.get("idx") in s["fwd_channels"]:
            return f"[{e['channel']}] {e['name']}: {e['text']}"
        if kind == "position" and s["fwd_positions"]:
            lat, lon = e["lat"], e["lon"]
            return tr(f"{e['label']}: poziție GPS nouă", f"{e['label']}: new GPS position") + "\n" + _map_link(lat, lon)
        if kind == "bot" and e.get("bot") in s["fwd_bots"]:
            return f"[{e['bot_name']}] → {e['to']}: {e['text']}"
        return None

    def where(self, pubkey: str | None) -> str | None:
        """Last known place of a node, as a map link: its newest position, else the one in its advert."""
        if not pubkey or not self.store:
            return None
        p = self.store.last_position(pubkey)
        node = self.store.node(pubkey) or {}
        if not p and node.get("lat") is not None and (node["lat"] or node.get("lon")):
            p = {"lat": node["lat"], "lon": node["lon"], "source": "advert", "ts": node.get("last_advert"), "via": None}
        if not p:
            return None
        src = {"gps": "GPS", "advert": "advert", "home": tr("acasă (auzit direct)", "home (heard directly)"),
               "repeater": tr(f"estimat după repetorul {p.get('via')}", f"estimated from repeater {p.get('via')}")
               }.get(p["source"], p["source"])
        age = ""
        if p.get("ts"):
            m = int((time.time() - p["ts"]) / 60)
            age = (tr("chiar acum", "just now") if m < 1 else tr(f"acum {m} min", f"{m} min ago") if m < 120
                   else tr(f"acum {m // 60} h", f"{m // 60} h ago") if m < 2880
                   else tr(f"acum {m // 1440} zile", f"{m // 1440} days ago"))
        return f"{tr('Locație', 'Location')}: {src}" + (f", {age}" if age else "") + "\n" + _map_link(p["lat"], p["lon"])

    def push(self, event: dict) -> None:
        text = self.format(event)
        if not text:
            return
        if self.settings["fwd_where"] and event.get("kind") in ("dm", "bot"):
            loc = self.where(event.get("pubkey"))
            if loc:
                text += "\n" + loc
        try:
            self._queue.put_nowait(text)
        except asyncio.QueueFull:
            pass                                          # the chat is down or too slow: drop, never block the radio

    # ---- sending -------------------------------------------------------------------------
    async def loop(self) -> None:
        while True:
            text = await self._queue.get()
            now = time.time()
            self._chat_sent = [t for t in self._chat_sent if now - t < 3600]
            if len(self._chat_sent) >= MAX_PER_HOUR:
                if not self._warned:
                    self._warned = True
                    await self.note(tr(f"limită de {MAX_PER_HOUR} mesaje/oră în chat atinsă, sar peste restul",
                                       f"limit of {MAX_PER_HOUR} chat messages/hour reached, skipping the rest"))
                continue
            self._warned = False
            self._chat_sent.append(now)
            err = await asyncio.to_thread(deliver, self.settings, text)
            if err:
                await self.note(tr("chat-ul nu a primit mesajul: ", "the chat did not get the message: ") + err)


def preview(s: dict, bots: list[dict], channel_names: dict[int, str], sample: str, where: str) -> list[dict[str, Any]]:
    """What the relay would post, for the editor's preview."""
    out = []
    loc = ("\n" + tr("Locație: GPS, acum 4 min", "Location: GPS, 4 min ago") + "\n" + _map_link(44.4325, 26.1039)) if s["fwd_where"] else ""
    if s["fwd_dm"]:
        out.append({"when": "DM", "text": tr("DM de la ", "DM from ") + f"{sample}: !ping" + loc})
    for idx in s["fwd_channels"]:
        out.append({"when": channel_names.get(idx, f"#{idx}"), "text": f"[{channel_names.get(idx, idx)}] {sample}: " + tr("salut tuturor", "hi all")})
    if s["fwd_positions"]:
        out.append({"when": "GPS", "text": tr(f"{sample}: poziție GPS nouă", f"{sample}: new GPS position") + "\n" + _map_link(44.4325, 26.1039)})
    names = {b["id"]: b["name"] for b in bots}
    for bid in s["fwd_bots"]:
        if bid in names:
            out.append({"when": names[bid], "text": f"[{names[bid]}] → {sample}: …" + loc})
    return out


TYPES[Relay.TYPE] = Relay

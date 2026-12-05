"""Bot types. Each bot runs on one radio link; several bots can share a link."""
from __future__ import annotations

import asyncio
import logging
import math
import re
import time
from datetime import datetime
from typing import TYPE_CHECKING, Any

from .i18n import tr

if TYPE_CHECKING:
    from .link import RadioLink
    from .manager import Manager

log = logging.getLogger("meshbot")

# Rough error radius per source, in metres, drawn as a circle on the map.
ACCURACY = {"gps": 25, "advert": 50, "home": 1500, "repeater": 6000}
MAX_SENDS_PER_HOUR = 20          # per bot: a wrong rule must not flood the mesh


# ---- shared helpers ------------------------------------------------------------------------
def render(template: str, values: dict[str, Any]) -> str:
    """Fills {name} placeholders; unknown ones stay as written."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0), template)


# Placeholders work in both languages: {ora} and {time} are the same thing.
ALIASES = {"ora": "time", "data": "date", "membri": "members", "pe_harta": "on_map", "unde": "where",
           "nume": "name", "membru": "member", "zona": "zone", "minute": "minutes"}


def values(now: datetime, members: int, on_map: int, where: str, bot: str, **extra) -> dict[str, Any]:
    v = {"ora": now.strftime("%H:%M"), "data": now.strftime("%d.%m"), "membri": members, "pe_harta": on_map,
         "unde": where, "bot": bot, **extra}
    return with_aliases(v)


def with_aliases(v: dict[str, Any]) -> dict[str, Any]:
    return {**v, **{en: v[ro] for ro, en in ALIASES.items() if ro in v}}


def _clip(v, lo, hi, default):
    try:
        return max(lo, min(hi, type(default)(v)))
    except (TypeError, ValueError):
        return default


def _keys(v) -> list[str]:
    return [k.lower() for k in (v or []) if isinstance(k, str) and re.fullmatch(r"[0-9a-fA-F]{64}", k)][:20]


def _chans(v) -> list[int]:
    out = []
    for x in v or []:
        try:
            x = int(x)
        except (TypeError, ValueError):
            continue
        if 0 <= x < 40 and x not in out:
            out.append(x)
    return out[:8]


def _chan(v):
    try:
        return None if v in (None, "", "null") else max(0, min(7, int(v)))
    except (TypeError, ValueError):
        return None


def _distance_m(a_lat, a_lon, b_lat, b_lon) -> float:
    r = 6371000
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lon - a_lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def _gps_from_lpp(lpp: Any) -> tuple[float, float] | None:
    for item in lpp if isinstance(lpp, list) else []:
        if item.get("type") in ("gps", 136):
            v = item.get("value")
            lat, lon = (v.get("latitude"), v.get("longitude")) if isinstance(v, dict) else (v[0], v[1])
            if lat or lon:
                return float(lat), float(lon)
    return None


# ---- base ----------------------------------------------------------------------------------
class BaseBot:
    TYPE = ""
    LABEL = ("", "")                   # (ro, en)
    BLURB = ("", "")
    DEFAULTS: dict[str, Any] = {}
    DEFAULTS_EN: dict[str, Any] = {}   # texts that differ in English

    @classmethod
    def label(cls) -> str:
        return tr(*cls.LABEL)

    @classmethod
    def blurb(cls) -> str:
        return tr(*cls.BLURB)

    @classmethod
    def defaults(cls) -> dict[str, Any]:
        return {**cls.DEFAULTS, **(cls.DEFAULTS_EN if tr("ro", "en") == "en" else {})}

    def __init__(self, row: dict, link: "RadioLink", manager: "Manager") -> None:
        self.id = row["id"]
        self.name = row["name"]
        self.settings = self.clean({**self.defaults(), **(row.get("settings") or {})})
        self.link = link
        self.manager = manager
        self.store = manager.store
        self._task: asyncio.Task | None = None
        self._sent: list[float] = []

    @classmethod
    def clean(cls, s: dict) -> dict:
        """Validates settings coming from the web page. Unknown keys are dropped."""
        return {k: s.get(k, v) for k, v in cls.DEFAULTS.items()}

    # lifecycle: start() runs when the radio connects, stop() when it goes away
    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop_safe())

    def stop(self) -> None:
        if self._task:
            self._task.cancel()
            self._task = None

    async def _loop_safe(self) -> None:
        try:
            await self.loop()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.exception("%s crashed", self.name)
            await self.note(tr("eroare: ", "error: ") + str(exc))

    async def loop(self) -> None:          # override for periodic work
        return

    def commands(self) -> list[str]:       # words shown in the help reply
        return []

    async def on_dm(self, ctx: dict) -> str | None:
        return None

    async def on_channel(self, ctx: dict) -> str | None:   # ctx["word"] is the command without "!"
        return None

    async def on_heard(self, pubkey: str | None) -> None:
        return

    # sending, with a per-bot hourly cap
    def _allow(self) -> bool:
        now = time.time()
        self._sent = [t for t in self._sent if now - t < 3600]
        if len(self._sent) >= MAX_SENDS_PER_HOUR:
            return False
        self._sent.append(now)
        return True

    async def notify(self, text: str, dm: list[str], channel: int | None) -> None:
        for key in dm:
            if not self._allow():
                await self.note(tr(f"limită de {MAX_SENDS_PER_HOUR} mesaje/oră atinsă, nu mai trimit",
                                    f"limit of {MAX_SENDS_PER_HOUR} messages/hour reached, not sending"))
                return
            node = self.store.node(key) or {}
            await self.link.send_dm(key, text, node.get("name") or key[:8], by=self)
        if channel is not None and self._allow():
            await self.link.send_channel(channel, text, by=self)

    def values(self) -> dict[str, Any]:
        now = datetime.now()
        members = self.store.members()
        on_map = sum(1 for m in members if self.store.last_position(m["pubkey"]))
        return values(now, len(members), on_map, self.manager.where_summary(), self.name)

    async def note(self, text: str) -> None:
        await self.manager.note(f"[{self.name}] {text}")


# ---- Localizator ---------------------------------------------------------------------------
class Locator(BaseBot):
    TYPE = "locator"
    LABEL = ("Localizator", "Locator")
    BLURB = ("Cere poziția membrilor și o pune pe hartă. Răspunde la !ping, !unde, !acum.",
             "Asks members for their position and puts it on the map. Answers !ping, !where, !now.")
    DEFAULTS = {"poll_min": 15, "gap_s": 20, "ask_gps": True, "home_lat": None, "home_lon": None,
                "cmd_ping": True, "cmd_unde": True, "cmd_acum": True, "channels": []}

    @classmethod
    def clean(cls, s: dict) -> dict:
        d = cls.DEFAULTS

        def coord(v, lim):
            try:
                v = float(v)
                return v if -lim <= v <= lim else None
            except (TypeError, ValueError):
                return None
        return {"poll_min": _clip(s.get("poll_min"), 10, 1440, d["poll_min"]),
                "gap_s": _clip(s.get("gap_s"), 5, 300, d["gap_s"]),
                "ask_gps": bool(s.get("ask_gps", True)),
                "home_lat": coord(s.get("home_lat"), 90), "home_lon": coord(s.get("home_lon"), 180),
                "cmd_ping": bool(s.get("cmd_ping", True)), "cmd_unde": bool(s.get("cmd_unde", True)),
                "cmd_acum": bool(s.get("cmd_acum", True)), "channels": _chans(s.get("channels"))}

    def __init__(self, *a) -> None:
        super().__init__(*a)
        self._wake = asyncio.Event()

    def poll_now(self) -> None:
        self._wake.set()

    def commands(self) -> list[str]:
        s = self.settings
        return [w for w, on in (("ping", s["cmd_ping"]), (tr("unde", "where"), s["cmd_unde"]),
                                (tr("acum", "now"), s["cmd_acum"])) if on]

    async def loop(self) -> None:
        await asyncio.sleep(5)
        while True:
            for m in self.store.members():
                if not self.link.connected:
                    return
                try:
                    await self.locate(m["pubkey"], ask_gps=self.settings["ask_gps"])
                except Exception as exc:
                    log.warning("locating %s failed: %s", m["label"], exc)
                await asyncio.sleep(self.settings["gap_s"])
            self._wake.clear()
            try:
                await asyncio.wait_for(self._wake.wait(), self.settings["poll_min"] * 60)
            except asyncio.TimeoutError:
                pass

    async def on_heard(self, pubkey: str | None) -> None:
        if pubkey and self.store.member(pubkey):
            await self.locate(pubkey, ask_gps=False)

    async def locate(self, pubkey: str, ask_gps: bool) -> dict | None:
        """Best position we can get: GPS by telemetry, else the advert, else the route."""
        member = self.store.member(pubkey)
        label = member["label"] if member else pubkey[:8]
        node = self.store.node(pubkey)
        pos = None
        mc, contact = self.link.mc, self.link.contact(pubkey)
        if ask_gps and mc and contact:
            lpp = await mc.commands.req_telemetry_sync(contact, min_timeout=8)
            if lpp:
                self.manager.heard(pubkey)
                gps = _gps_from_lpp(lpp)
                if gps:
                    pos = self.store.add_position(pubkey, gps[0], gps[1], "gps", ACCURACY["gps"])
                    await self.manager.note(f"{label}: GPS {gps[0]:.5f}, {gps[1]:.5f}")
                    await self.manager.relay({"kind": "position", "pubkey": pubkey, "label": label,
                                              "lat": gps[0], "lon": gps[1], "device": self.link.device["id"]})
                else:
                    await self.manager.note(label + tr(": a răspuns, dar nu trimite locația botului",
                                                       ": answered, but does not share its location with the bot"))
            else:
                await self.manager.note(label + tr(": nu a răspuns la cererea de locație", ": did not answer the location request"))
        if pos is None and node:
            pos = self._position_from_node(pubkey, node)
        if pos:
            await self.manager.broadcast({"type": "position", "pubkey": pubkey, "position": pos})
        return pos

    def _position_from_node(self, pubkey: str, node: dict) -> dict | None:
        recent = node.get("last_advert") and time.time() - node["last_advert"] < 3600
        fixed = node.get("type") in (2, 3, 4)               # repeaters, rooms, sensors don't move
        if (recent or fixed) and node.get("lat") is not None:
            return self._maybe_store(pubkey, node["lat"], node["lon"], "advert", None, None)
        hops = node.get("out_hops", -1)
        home_lat, home_lon = self.settings["home_lat"], self.settings["home_lon"]
        if hops == 0 and home_lat is not None:
            return self._maybe_store(pubkey, home_lat, home_lon, "home", "direct", 0)
        if hops and hops > 0 and node.get("out_path"):
            width = 2 * max(1, node.get("out_hash_len") or 1)
            last_hop = node["out_path"][-width:]            # the repeater closest to the member
            matches = [n for n in self.store.nodes_by_prefix(last_hop) if n.get("lat") is not None]
            if len(matches) == 1:
                r = matches[0]
                return self._maybe_store(pubkey, r["lat"], r["lon"], "repeater", r["name"], hops)
        return None

    def _maybe_store(self, pubkey, lat, lon, source, via, hops) -> dict:
        """Stores an inferred position only when it changed, so the history stays readable."""
        last = self.store.last_position(pubkey)
        if last and last["source"] == source and abs(last["lat"] - lat) < 1e-6 and abs(last["lon"] - lon) < 1e-6:
            return last
        return self.store.add_position(pubkey, lat, lon, source, ACCURACY[source], via, hops)

    async def on_dm(self, ctx: dict) -> str | None:
        if not ctx["trusted"]:
            return None
        w, s = ctx["word"], self.settings
        if w in ("ping", "p") and s["cmd_ping"]:
            snr, plen = ctx["snr"], ctx["path_len"]
            if plen is None or plen == 255:
                # 255 = direct routing: the hop count isn't in the message, so take it from the known route
                known = (self.store.node(ctx["sender"]["pubkey"]) or {}).get("out_hops", -1)
                hops = (tr("direct, fără repetoare", "direct, no repeaters") if known == 0 else
                        tr(f"rută directă, {known} hop(uri)", f"direct route, {known} hop(s)") if known is not None and known > 0
                        else tr("rută directă", "direct route"))
            else:
                hops = tr(f"flood, {plen} hop(uri)", f"flood, {plen} hop(s)")
            return f"pong · {hops}" + (f" · SNR {snr:.1f}" if snr is not None else "")
        if w in ("unde", "where", "loc") and s["cmd_unde"]:
            return self.manager.where_summary()
        if w in ("acum", "now") and s["cmd_acum"]:
            self.poll_now()
            return tr("ok, îi caut acum pe toți", "ok, looking for everyone now")
        return None

    async def on_channel(self, ctx: dict) -> str | None:
        # Positions are private: only on a private channel, where only the group holds the key.
        if not ctx["trusted"] or not self._allow():
            return None
        w, s = ctx["word"], self.settings
        if w in ("ping", "p") and s["cmd_ping"]:
            plen, snr = ctx["path_len"], ctx["snr"]
            hops = "direct" if plen in (0, None) else (tr("rută directă", "direct route") if plen == 255
                                                       else tr(f"{plen} hop(uri)", f"{plen} hop(s)"))
            return f"pong {ctx['name']} · {hops}" + (f" · SNR {snr:.1f}" if snr is not None else "")
        if w in ("unde", "where", "loc") and s["cmd_unde"]:
            return self.manager.where_summary()
        if w in ("acum", "now") and s["cmd_acum"]:
            self.poll_now()
            return tr("ok, îi caut acum pe toți", "ok, looking for everyone now")
        return None


# ---- Asistent ------------------------------------------------------------------------------
class Assistant(BaseBot):
    TYPE = "assistant"
    LABEL = ("Asistent", "Assistant")
    BLURB = ("Comenzile tale: când primește o comandă, de exemplu !info, răspunde cu textul ales.",
             "Your own commands: when it gets a command such as !info, it answers with the text you chose.")
    DEFAULTS = {"audience": "grup", "cooldown_s": 10, "channels": [],
                "commands": [{"word": "salut", "reply": "Salut, {nume}! Sunt {bot}. Ora {ora}."},
                             {"word": "info", "reply": "{membri} membri, {pe_harta} pe hartă."}]}
    DEFAULTS_EN = {"commands": [{"word": "hello", "reply": "Hi, {name}! I'm {bot}. It's {time}."},
                                {"word": "info", "reply": "{members} members, {on_map} on the map."}]}

    @classmethod
    def clean(cls, s: dict) -> dict:
        cmds = []
        for c in (s.get("commands") or [])[:20]:
            word = re.sub(r"\s+", "", str((c or {}).get("word", "")).lower()).lstrip("!")[:20]   # stored without "!"
            reply = str((c or {}).get("reply", "")).strip()[:140]
            if word and reply:
                cmds.append({"word": word, "reply": reply})
        return {"audience": "oricine" if s.get("audience") == "oricine" else "grup",
                "cooldown_s": _clip(s.get("cooldown_s"), 0, 3600, 10), "commands": cmds,
                "channels": _chans(s.get("channels"))}

    def __init__(self, *a) -> None:
        super().__init__(*a)
        self._last: dict[str, float] = {}

    def commands(self) -> list[str]:
        return [c["word"] for c in self.settings["commands"]]

    def _vals(self, ctx: dict) -> dict:
        v = {**self.values(), "nume": ctx["name"], "snr": f"{ctx['snr']:.1f}" if ctx["snr"] is not None else "?"}
        if not ctx["trusted"]:
            v["unde"] = tr("pozițiile sunt private", "positions are private")   # strangers and open channels never see them
        return with_aliases(v)

    async def on_dm(self, ctx: dict) -> str | None:
        if self.settings["audience"] == "grup" and not ctx["trusted"]:
            return None
        cmd = next((c for c in self.settings["commands"] if c["word"] == ctx["word"]), None)
        if not cmd:
            return None
        key = ctx["sender"]["pubkey"]
        if time.time() - self._last.get(key, 0) < self.settings["cooldown_s"] or not self._allow():
            return None
        self._last[key] = time.time()
        return render(cmd["reply"], self._vals(ctx))

    async def on_channel(self, ctx: dict) -> str | None:
        # On # and public channels anyone can write, so "grup" answers only on private channels.
        if self.settings["audience"] == "grup" and not ctx["trusted"]:
            return None
        cmd = next((c for c in self.settings["commands"] if c["word"] == ctx["word"]), None)
        if not cmd or not self._allow():
            return None
        return render(cmd["reply"], self._vals(ctx))


# ---- Santinelă -----------------------------------------------------------------------------
class Sentinel(BaseBot):
    TYPE = "sentinel"
    LABEL = ("Santinelă", "Sentinel")
    BLURB = ("Te anunță când un membru intră sau iese dintr-o zonă, ori nu mai e auzit.",
             "Tells you when a member enters or leaves an area, or goes quiet.")
    DEFAULTS = {"watch": [], "silent_min": 120, "zone_on": False, "zone_name": "acasă", "zone_lat": None,
                "zone_lon": None, "zone_radius_m": 300, "zone_when": "ambele", "notify_dm": [], "notify_channel": None,
                "msg_silent": "{membru} nu a mai fost auzit de {minute} min",
                "msg_enter": "{membru} a ajuns {zona} ({ora})", "msg_exit": "{membru} a plecat din {zona} ({ora})"}
    DEFAULTS_EN = {"zone_name": "home", "msg_silent": "{member} has not been heard for {minutes} min",
                   "msg_enter": "{member} arrived at {zone} ({time})", "msg_exit": "{member} left {zone} ({time})"}

    @classmethod
    def clean(cls, s: dict) -> dict:
        d = cls.defaults()

        def num(v, lo, hi):
            try:
                v = float(v)
                return v if lo <= v <= hi else None
            except (TypeError, ValueError):
                return None
        silent = _clip(s.get("silent_min"), 0, 10080, 120)
        return {"watch": _keys(s.get("watch")), "silent_min": 0 if silent == 0 else max(15, silent),
                "zone_on": bool(s.get("zone_on")), "zone_name": str(s.get("zone_name") or d["zone_name"])[:24],
                "zone_lat": num(s.get("zone_lat"), -90, 90), "zone_lon": num(s.get("zone_lon"), -180, 180),
                "zone_radius_m": _clip(s.get("zone_radius_m"), 50, 50000, 300),
                "zone_when": s.get("zone_when") if s.get("zone_when") in ("intrare", "iesire", "ambele") else "ambele",
                "notify_dm": _keys(s.get("notify_dm")), "notify_channel": _chan(s.get("notify_channel")),
                **{k: (str(s.get(k) or d[k]).strip()[:140]) for k in ("msg_silent", "msg_enter", "msg_exit")}}

    def __init__(self, *a) -> None:
        super().__init__(*a)
        self._inside: dict[str, bool] = {}
        self._silent: set[str] = set()

    async def loop(self) -> None:
        await asyncio.sleep(20)
        while True:
            await self.check()
            await asyncio.sleep(60)

    async def check(self) -> None:
        s = self.settings
        if not s["notify_dm"] and s["notify_channel"] is None:
            return
        members = [m for m in self.store.members() if not s["watch"] or m["pubkey"] in s["watch"]]
        now = time.time()
        for m in members:
            key, label = m["pubkey"], m["label"]
            if s["silent_min"]:
                seen = self.manager.seen(key)
                quiet = seen is not None and now - seen > s["silent_min"] * 60
                if quiet and key not in self._silent:
                    self._silent.add(key)
                    await self.alert(s["msg_silent"], label, minutes=int((now - seen) / 60))
                elif not quiet:
                    self._silent.discard(key)
            if s["zone_on"] and s["zone_lat"] is not None:
                p = self.store.last_position(key)
                if not p or (p.get("accuracy_m") or 0) > s["zone_radius_m"]:
                    continue                             # too vague to tell inside from outside
                inside = _distance_m(p["lat"], p["lon"], s["zone_lat"], s["zone_lon"]) <= s["zone_radius_m"]
                was = self._inside.get(key)
                self._inside[key] = inside
                if was is None or was == inside:
                    continue                             # first look, or nothing changed
                if inside and s["zone_when"] in ("intrare", "ambele"):
                    await self.alert(s["msg_enter"], label)
                elif not inside and s["zone_when"] in ("iesire", "ambele"):
                    await self.alert(s["msg_exit"], label)

    async def alert(self, template: str, member: str, minutes: int | None = None) -> None:
        text = render(template, with_aliases({**self.values(), "membru": member, "zona": self.settings["zone_name"],
                                              "minute": minutes if minutes is not None else ""}))
        await self.notify(text, self.settings["notify_dm"], self.settings["notify_channel"])


# ---- Mesaj programat -----------------------------------------------------------------------
class Schedule(BaseBot):
    TYPE = "schedule"
    LABEL = ("Mesaj programat", "Scheduled message")
    BLURB = ("Trimite un mesaj la o oră fixă, pe canalul tău privat sau prin DM.",
             "Sends a message at a set time, on your private channel or by DM.")
    DEFAULTS = {"time": "08:00", "days": [0, 1, 2, 3, 4, 5, 6], "notify_channel": None, "notify_dm": [],
                "text": "Bună dimineața! {pe_harta}/{membri} membri pe hartă. {unde}"}
    DEFAULTS_EN = {"text": "Good morning! {on_map}/{members} members on the map. {where}"}

    @classmethod
    def clean(cls, s: dict) -> dict:
        t = str(s.get("time") or "08:00")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t):
            t = "08:00"
        days = sorted({int(d) for d in (s.get("days") or []) if str(d).isdigit() and 0 <= int(d) <= 6})
        return {"time": t, "days": days, "notify_channel": _chan(s.get("notify_channel")),
                "notify_dm": _keys(s.get("notify_dm")), "text": str(s.get("text") or "").strip()[:140] or cls.defaults()["text"]}

    async def loop(self) -> None:
        key = f"schedule:{self.id}:last"
        while True:
            now = datetime.now()
            today = now.strftime("%Y-%m-%d")
            s = self.settings
            if (now.strftime("%H:%M") == s["time"] and now.weekday() in s["days"]
                    and self.store.get(key) != today):
                self.store.put(key, today)               # once a day, even across restarts
                await self.notify(render(s["text"], self.values()), s["notify_dm"], s["notify_channel"])
            await asyncio.sleep(20)


TYPES: dict[str, type[BaseBot]] = {c.TYPE: c for c in (Locator, Assistant, Sentinel, Schedule)}

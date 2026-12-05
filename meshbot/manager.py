"""Keeps one RadioLink per radio that has bots on it, and restarts only what a change touches."""
from __future__ import annotations

import json
import logging
import time
from typing import Awaitable, Callable

from .bots import TYPES, Locator
from .config import Config
from .db import Store
from .i18n import tr
from .link import RadioLink
from .relay import Relay

log = logging.getLogger("meshbot")
Broadcast = Callable[[dict], Awaitable[None]]


class Manager:
    def __init__(self, cfg: Config, store: Store, broadcast: Broadcast) -> None:
        self.cfg = cfg
        self.store = store
        self.broadcast = broadcast
        self.links: dict[int, RadioLink] = {}
        self._sig: dict[int, str] = {}
        self.free: dict[int, Relay] = {}               # relays on no radio: they need no link to run
        self._fsig: dict[int, str] = {}
        self._heard: dict[str, float] = {}

    # ---- first run: turn the old config.json settings into a radio and a Localizator -----------
    def migrate(self) -> None:
        if self.store.devices() or self.store.bots():
            if self.store.get("setup_done") is None:
                self.store.put("setup_done", True)      # an install from before the setup guide existed
            return
        c = self.cfg
        if not {"transport", "serial_port", "tcp_host"} & c.file_keys:
            return                                       # fresh install: the setup guide adds the radio
        did = self.store.save_device({"name": tr("Radio USB", "USB radio") if c.transport == "serial" else tr("Radio WiFi", "WiFi radio"),
                                      "transport": c.transport, "serial_port": c.serial_port,
                                      "tcp_host": c.tcp_host, "tcp_port": c.tcp_port})
        self.store.save_bot({"name": Locator.label(), "type": "locator", "device_id": did, "enabled": True,
                             "settings": Locator.clean({"poll_min": c.poll_interval_s // 60, "gap_s": c.poll_gap_s,
                                                        "home_lat": c.home_lat, "home_lon": c.home_lon})})
        if c.admins and self.store.get("admins") is None:
            self.store.put("admins", [a.lower() for a in c.admins])
        self.store.put("setup_done", True)

    # ---- links ---------------------------------------------------------------------------
    async def sync(self) -> None:
        """Starts, restarts or stops links so they match the radios and bots in the database."""
        devices = {d["id"]: d for d in self.store.devices()}
        rows = [b for b in self.store.bots() if b["enabled"] and b["type"] in TYPES]
        bots = [b for b in rows if b["device_id"] in devices]
        free = {b["id"]: b for b in rows if b["type"] == "relay" and b["device_id"] not in devices}
        for bid in list(self.free):
            if self._fsig.get(bid) != json.dumps(free.get(bid), sort_keys=True, default=str):
                self.free.pop(bid).stop()
                self._fsig.pop(bid, None)
        for bid, row in free.items():
            if bid not in self.free:
                r = Relay({**row, "device_id": None}, None, self)
                self.free[bid], self._fsig[bid] = r, json.dumps(row, sort_keys=True, default=str)
                r.start()
        wanted: dict[int, str] = {}
        for did, d in devices.items():
            mine = [b for b in bots if b["device_id"] == did]
            if mine:
                wanted[did] = json.dumps([d, mine], sort_keys=True, default=str)
        for did in list(self.links):
            if self._sig.get(did) != wanted.get(did):
                await self.links.pop(did).stop()
                self._sig.pop(did, None)
        for did, sig in wanted.items():
            if did in self.links:
                continue
            link = RadioLink(devices[did], self)
            link.bots = [TYPES[b["type"]](b, link, self) for b in bots if b["device_id"] == did]
            self.links[did] = link
            self._sig[did] = sig
            link.start()
        await self.status_changed()

    async def shutdown(self) -> None:
        for link in list(self.links.values()):
            await link.stop()
        self.links.clear()
        for r in self.free.values():
            r.stop()
        self.free.clear()

    def running_bots(self):
        return [b for link in self.links.values() for b in link.bots] + list(self.free.values())

    def link_status(self, did: int) -> dict:
        link = self.links.get(did)
        return link.status() if link else {"id": did, "connected": False, "idle": True}

    # ---- what the map page needs ---------------------------------------------------------
    def locator(self) -> Locator | None:
        return next((b for b in self.running_bots() if isinstance(b, Locator)), None)

    def status(self) -> dict:
        loc = self.locator()
        if loc:
            return loc.link.status()
        return {"connected": False, "radio": None, "error": tr("niciun Localizator activ", "no Locator running")}

    def home(self) -> list:
        loc = self.locator()
        if loc:
            return [loc.settings["home_lat"], loc.settings["home_lon"]]
        row = next((b for b in self.store.bots() if b["type"] == "locator"), None)
        s = (row or {}).get("settings") or {}
        return [s.get("home_lat"), s.get("home_lon")]

    def poll_now(self) -> None:
        for b in self.running_bots():
            if isinstance(b, Locator):
                b.poll_now()

    # ---- shared knowledge ----------------------------------------------------------------
    def heard(self, pubkey: str) -> None:
        self._heard[pubkey] = time.time()

    def seen(self, pubkey: str) -> float | None:
        """Last time anything came from this node: a reply, a DM, an advert, or a new position."""
        p = self.store.last_position(pubkey)
        ts = [t for t in (self._heard.get(pubkey), (p or {}).get("ts")) if t]
        return max(ts) if ts else None

    def admins(self) -> list[str]:
        return self.store.get("admins", []) or []

    def is_trusted(self, pubkey: str) -> bool:
        return bool(self.store.member(pubkey)) or any(pubkey.startswith(a) for a in self.admins())

    def where_summary(self) -> str:
        parts = []
        for m in self.store.members():
            pos = self.store.last_position(m["pubkey"])
            if not pos:
                parts.append(f"{m['label']}: ?")
                continue
            age = int((time.time() - pos["ts"]) / 60)
            where = pos["via"] if pos["source"] == "repeater" else pos["source"]
            parts.append(f"{m['label']}: {where} {age}m")
        return " | ".join(parts)[:140] or tr("niciun membru", "no members")

    # ---- events --------------------------------------------------------------------------
    async def relay(self, event: dict) -> None:
        """Hands what happened on the mesh to every relay; each one keeps what its owner picked."""
        for b in self.running_bots():
            if isinstance(b, Relay):
                try:
                    b.push(event)
                except Exception as exc:
                    log.warning("%s: %s", b.name, exc)

    async def note(self, text: str) -> None:
        log.info(text)
        row = self.store.log(text)
        await self.broadcast({"type": "log", **row})

    async def status_changed(self) -> None:
        await self.broadcast({"type": "status", **self.status()})
        await self.broadcast({"type": "bots"})

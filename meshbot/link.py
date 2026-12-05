"""One connection to one companion radio, shared by every bot that runs on it."""
from __future__ import annotations

import asyncio
import logging
import time
from typing import TYPE_CHECKING, Any

from meshcore import EventType, MeshCore

if TYPE_CHECKING:
    from .bots import BaseBot
    from .manager import Manager

log = logging.getLogger("meshbot")


class RadioLink:
    def __init__(self, device: dict, manager: "Manager") -> None:
        self.device = device
        self.manager = manager
        self.store = manager.store
        self.bots: list["BaseBot"] = []
        self.mc: MeshCore | None = None
        self.connected = False
        self.self_info: dict[str, Any] = {}
        self.error: str | None = None
        self._task: asyncio.Task | None = None
        self._channels: list[dict] | None = None

    @property
    def name(self) -> str:
        return self.device["name"]

    # ---- lifecycle -----------------------------------------------------------------------
    def start(self) -> None:
        self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        for b in self.bots:
            b.stop()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass
        if self.mc:
            try:
                await self.mc.disconnect()
            except Exception:
                pass
        self.mc = None
        self.connected = False

    async def _run(self) -> None:
        """Connects, and reconnects forever if the radio goes away."""
        while True:
            try:
                await self._session()
            except asyncio.CancelledError:
                raise
            except Exception as exc:                     # radio unplugged, wrong port, host unreachable, ...
                self.error = str(exc) or exc.__class__.__name__
                log.warning("%s: session ended: %s", self.name, self.error)
            self.connected = False
            for b in self.bots:
                b.stop()
            await self.manager.status_changed()
            await asyncio.sleep(10)

    async def _session(self) -> None:
        d = self.device
        if d["transport"] == "tcp":
            mc = await MeshCore.create_tcp(d["tcp_host"], int(d.get("tcp_port") or 5000))
            where = f"{d['tcp_host']}:{d.get('tcp_port') or 5000}"
        else:
            mc = await MeshCore.create_serial(d["serial_port"], 115200)
            where = d["serial_port"]
        if mc is None:
            raise ConnectionError(f"niciun radio nu răspunde pe {where}")
        self.mc, self.self_info, self.connected, self.error = mc, mc.self_info or {}, True, None
        self._channels = None
        await self.note(f"radio conectat: {self.self_info.get('name', '?')} ({self.name})")
        await self.manager.status_changed()

        await self.sync_contacts()
        mc.subscribe(EventType.CONTACT_MSG_RECV, self._on_dm)
        mc.subscribe(EventType.ADVERTISEMENT, self._on_heard)
        mc.subscribe(EventType.PATH_UPDATE, self._on_heard)
        mc.subscribe(EventType.NEW_CONTACT, self._on_heard)
        await mc.start_auto_message_fetching()

        for b in self.bots:
            b.start()
        try:
            while mc.is_connected:
                await asyncio.sleep(2)
        finally:
            for b in self.bots:
                b.stop()
            try:
                await mc.disconnect()
            except Exception:
                pass
            self.mc = None

    # ---- contacts ------------------------------------------------------------------------
    async def sync_contacts(self) -> None:
        assert self.mc
        res = None
        for attempt in range(4):                         # right after connecting the radio can answer BAD_STATE
            res = await self.mc.commands.get_contacts()
            if res.type != EventType.ERROR:
                break
            await asyncio.sleep(2 + attempt * 2)
        if res is None or res.type == EventType.ERROR:
            log.warning("%s: get_contacts failed: %s", self.name, res and res.payload)
            return
        for c in res.payload.values():
            self.store.upsert_node(c)
        await self.manager.broadcast({"type": "nodes"})

    def contact(self, pubkey: str) -> dict | None:
        return (self.mc.contacts or {}).get(pubkey) if self.mc else None

    async def _on_heard(self, event) -> None:
        pubkey = (event.payload or {}).get("public_key")
        if pubkey:
            self.manager.heard(pubkey)
        await self.sync_contacts()
        for b in self.bots:
            try:
                await b.on_heard(pubkey)
            except Exception as exc:
                log.warning("%s on_heard: %s", b.name, exc)

    # ---- channels ------------------------------------------------------------------------
    async def channels(self) -> list[dict]:
        """Names of the radio's channels. Secrets never leave this process."""
        if not self.mc or not self.connected:
            return []
        if self._channels is None:
            out = []
            for idx in range(8):
                res = await self.mc.commands.get_channel(idx)
                if res.type == EventType.ERROR:
                    break
                name = (res.payload or {}).get("channel_name") or ""
                if name:
                    out.append({"idx": idx, "name": name})
            self._channels = out
        return self._channels

    # ---- sending -------------------------------------------------------------------------
    async def send_dm(self, pubkey: str, text: str, who: str = "") -> bool:
        if not self.mc:
            return False
        try:
            res = await self.mc.commands.send_msg_with_retry(pubkey, text[:140])
            ok = res is not None and res.type != EventType.ERROR
        except Exception as exc:
            await self.note(f"DM către {who or pubkey[:8]} a eșuat: {exc}")
            return False
        await self.note(f"→ {who or pubkey[:8]}: {text[:140]} [{'livrat' if ok else 'nelivrat'}]")
        return ok

    async def send_channel(self, idx: int, text: str) -> bool:
        if not self.mc:
            return False
        res = await self.mc.commands.send_chan_msg(int(idx), text[:140])
        ok = res is not None and res.type != EventType.ERROR
        names = {c["idx"]: c["name"] for c in (self._channels or [])}
        await self.note(f"→ canal {names.get(int(idx), idx)}: {text[:140]}{'' if ok else ' [eșuat]'}")
        return ok

    # ---- direct messages -----------------------------------------------------------------
    async def _on_dm(self, event) -> None:
        p = event.payload or {}
        prefix = p.get("pubkey_prefix", "")
        text = (p.get("text") or "").strip()
        sender = next(iter(self.store.nodes_by_prefix(prefix)), None) if prefix else None
        name = sender["name"] if sender else prefix
        if sender:
            self.manager.heard(sender["pubkey"])
        await self.note(f"mesaj de la {name}: {text}")
        if not sender or not text:
            return
        trusted = self.manager.is_trusted(sender["pubkey"])
        ctx = {"sender": sender, "name": name, "text": text, "word": text.lower().split()[0],
               "trusted": trusted, "snr": p.get("SNR"), "path_len": p.get("path_len"), "ts": time.time()}
        for b in self.bots:                              # the first bot that knows the command answers
            try:
                reply = await b.on_dm(ctx)
            except Exception as exc:
                log.warning("%s on_dm: %s", b.name, exc)
                reply = None
            if reply:
                await self.send_dm(sender["pubkey"], reply, name)
                return
        if trusted:                                      # strangers get no answer: no airtime spent on them
            words = sorted({w for b in self.bots for w in b.commands()})
            await self.send_dm(sender["pubkey"], "comenzi: " + " · ".join(words) if words else "niciun bot activ", name)

    # ---- helpers -------------------------------------------------------------------------
    async def note(self, text: str) -> None:
        await self.manager.note(text)

    def status(self) -> dict:
        return {"id": self.device["id"], "name": self.name, "connected": self.connected,
                "radio": self.self_info.get("name"), "radio_pubkey": self.self_info.get("public_key"),
                "error": self.error}

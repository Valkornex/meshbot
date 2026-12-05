"""One connection to one companion radio, shared by every bot that runs on it."""
from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import secrets
import time
from typing import TYPE_CHECKING, Any

from meshcore import EventType, MeshCore

from .i18n import tr

if TYPE_CHECKING:
    from .bots import BaseBot
    from .manager import Manager

log = logging.getLogger("meshbot")

PUBLIC_KEY = bytes.fromhex("8b3387e9c5cdea6ac9e5edbaa115cd72")   # MeshCore's well-known Public channel
MAX_CHANNELS = 40
CHANNEL_GAP_S = 30          # at most one bot reply per channel every 30 s: every reply floods the mesh


def channel_kind(name: str, secret: bytes) -> str:
    """private: random key shared by hand · hashtag: key derived from the name, anyone can join · public."""
    if secret == PUBLIC_KEY:
        return "public"
    if name.startswith("#") or secret == hashlib.sha256(name.encode()).digest()[:16]:
        return "hashtag"
    return "private"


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
        self._secrets: dict[int, bytes] = {}
        self._chan_last: dict[int, float] = {}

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
            raise ConnectionError(tr("niciun radio nu răspunde pe ", "no radio answers on ") + where)
        self.mc, self.self_info, self.connected, self.error = mc, mc.self_info or {}, True, None
        self._channels = None
        await self.note(tr("radio conectat: ", "radio connected: ") + f"{self.self_info.get('name', '?')} ({self.name})")
        await self.manager.status_changed()

        await self.sync_contacts()
        mc.subscribe(EventType.CONTACT_MSG_RECV, self._on_dm)
        mc.subscribe(EventType.CHANNEL_MSG_RECV, self._on_channel)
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
    async def channels(self, fresh: bool = False) -> list[dict]:
        """The radio's channels: index, name, kind. Keys stay in this process unless asked for one by one."""
        if not self.mc or not self.connected:
            return []
        if self._channels is None or fresh:
            out = []
            for idx in range(MAX_CHANNELS):
                res = None
                for attempt in range(3 if idx == 0 else 1):  # busy right after connecting: slot 0 always exists
                    res = await self.mc.commands.get_channel(idx)
                    if res.type != EventType.ERROR:
                        break
                    await asyncio.sleep(1.5)
                if res.type == EventType.ERROR:
                    if idx == 0:
                        log.warning("%s: get_channel failed: %s", self.name, res.payload)
                        return []                            # nothing cached: the next call tries again
                    break
                self._slots = idx + 1
                p = res.payload or {}
                name, secret = p.get("channel_name") or "", p.get("channel_secret") or b""
                if name and any(secret):
                    self._secrets[idx] = secret
                    out.append({"idx": idx, "name": name, "kind": channel_kind(name, secret)})
            self._channels = out
        return self._channels

    def channel(self, idx: int) -> dict | None:
        return next((c for c in self._channels or [] if c["idx"] == idx), None)

    def channel_key(self, idx: int) -> str | None:
        c = self.channel(idx)
        return self._secrets[idx].hex() if c and c["kind"] == "private" else None

    async def add_channel(self, name: str, secret: bytes | None) -> dict:
        """Writes a channel into the first free slot. secret None: a new random private key."""
        assert self.mc
        chans = await self.channels(fresh=True)
        if any(c["name"].lower() == name.lower() for c in chans):
            raise ValueError(tr(f"canalul {name} e deja pe radio", f"channel {name} is already on the radio"))
        used = {c["idx"] for c in chans}
        free = next((i for i in range(getattr(self, "_slots", 8) or 8) if i not in used), None)
        if free is None:
            raise ValueError(tr("radioul nu mai are locuri libere pentru canale", "the radio has no free channel slots left"))
        if name.startswith("#"):
            secret = hashlib.sha256(name.encode()).digest()[:16]
        elif secret is None:
            secret = secrets.token_bytes(16)
        res = await self.mc.commands.set_channel(free, name, secret)
        if res.type == EventType.ERROR:
            raise ValueError(tr("radioul a refuzat canalul: ", "the radio refused the channel: ") + str(res.payload))
        await self.channels(fresh=True)
        await self.note(tr(f"canal adăugat pe {self.name}: ", f"channel added on {self.name}: ") + name)
        return {"idx": free, "name": name, "kind": channel_kind(name, secret),
                "key": secret.hex() if channel_kind(name, secret) == "private" else None}

    async def remove_channel(self, idx: int) -> None:
        assert self.mc
        c = self.channel(idx)
        res = await self.mc.commands.set_channel(idx, "", bytes(16))
        if res.type == EventType.ERROR:
            raise ValueError(tr("radioul a refuzat: ", "the radio refused: ") + str(res.payload))
        self._secrets.pop(idx, None)
        await self.channels(fresh=True)
        await self.note(tr(f"canal șters de pe {self.name}: ", f"channel removed from {self.name}: ") + str(c["name"] if c else idx))

    async def advert(self) -> bool:
        """Announces the radio to the mesh, so other devices can add it as a contact."""
        if not self.mc:
            return False
        res = await self.mc.commands.send_advert(flood=True)
        ok = res.type != EventType.ERROR
        await self.note(self.name + (tr(": advert trimis", ": advert sent") if ok else tr(": advertul a eșuat", ": advert failed")))
        return ok

    # ---- sending -------------------------------------------------------------------------
    async def send_dm(self, pubkey: str, text: str, who: str = "", by: "BaseBot | None" = None) -> bool:
        if not self.mc:
            return False
        try:
            res = await self.mc.commands.send_msg_with_retry(pubkey, text[:140])
            ok = res is not None and res.type != EventType.ERROR
        except Exception as exc:
            await self.note(tr(f"DM către {who or pubkey[:8]} a eșuat: ", f"DM to {who or pubkey[:8]} failed: ") + str(exc))
            return False
        await self.note(f"→ {who or pubkey[:8]}: {text[:140]} [{tr('livrat', 'delivered') if ok else tr('nelivrat', 'not delivered')}]")
        if ok and by:
            await self.manager.relay({"kind": "bot", "bot": by.id, "bot_name": by.name, "to": who or pubkey[:8],
                                      "pubkey": pubkey, "text": text[:140]})
        return ok

    async def send_channel(self, idx: int, text: str, by: "BaseBot | None" = None) -> bool:
        if not self.mc:
            return False
        res = await self.mc.commands.send_chan_msg(int(idx), text[:140])
        ok = res is not None and res.type != EventType.ERROR
        names = {c["idx"]: c["name"] for c in (self._channels or [])}
        await self.note(f"→ {tr('canal', 'channel')} {names.get(int(idx), idx)}: {text[:140]}{'' if ok else tr(' [eșuat]', ' [failed]')}")
        if ok and by:
            await self.manager.relay({"kind": "bot", "bot": by.id, "bot_name": by.name,
                                      "to": f"#{names.get(int(idx), idx)}", "text": text[:140]})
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
        await self.note(tr(f"mesaj de la {name}: ", f"message from {name}: ") + text)
        if text:
            await self.manager.relay({"kind": "dm", "device": self.device["id"], "name": name, "text": text,
                                      "pubkey": sender["pubkey"] if sender else None})
        if not sender or not text:
            return
        trusted = self.manager.is_trusted(sender["pubkey"])
        word = text.lower().split()[0].lstrip("!")      # commands are written !ping; by DM plain "ping" works too
        if not word:
            return
        ctx = {"sender": sender, "name": name, "text": text, "word": word,
               "trusted": trusted, "snr": p.get("SNR"), "path_len": p.get("path_len"), "ts": time.time()}
        for b in self.bots:                              # the first bot that knows the command answers
            try:
                reply = await b.on_dm(ctx)
            except Exception as exc:
                log.warning("%s on_dm: %s", b.name, exc)
                reply = None
            if reply:
                await self.send_dm(sender["pubkey"], reply, name, by=b)
                return
        if trusted:                                      # strangers get no answer: no airtime spent on them
            words = sorted({w for b in self.bots for w in b.commands()})
            await self.send_dm(sender["pubkey"], tr("comenzi: ", "commands: ") + " ".join("!" + w for w in words) if words
                               else tr("niciun bot activ", "no bot running"), name)

    # ---- channel messages ----------------------------------------------------------------
    async def _on_channel(self, event) -> None:
        """Commands on a channel start with "!". Everything else is people talking, and is left alone."""
        p = event.payload or {}
        idx, raw = p.get("channel_idx"), (p.get("text") or "").strip()
        m = re.match(r"^(.{1,32}?):\s*(.*)$", raw, re.S)
        sender, text = (m.group(1), m.group(2).strip()) if m else ("?", raw)
        if not text:
            return
        if self._channels is None:
            await self.channels()
        chan = self.channel(idx)
        if not chan:
            return
        await self.manager.relay({"kind": "channel", "device": self.device["id"], "idx": idx,
                                  "channel": chan["name"], "name": sender, "text": text})
        if not text.startswith("!") or len(text) < 2:
            return
        listeners = [b for b in self.bots if idx in (b.settings.get("channels") or [])]
        if not listeners:
            return
        await self.note(f"#{chan['name']} · {sender}: {text}")
        if time.time() - self._chan_last.get(idx, 0) < CHANNEL_GAP_S:
            await self.note(f"#{chan['name']}: " + tr("prea repede după ultimul răspuns, tac", "too soon after the last reply, staying quiet"))
            return
        ctx = {"channel": chan, "name": sender, "text": text[1:], "word": text[1:].lower().split()[0],
               "trusted": chan["kind"] == "private", "snr": p.get("SNR"), "path_len": p.get("path_len"),
               "ts": time.time(), "sender": None}
        for b in listeners:
            try:
                reply = await b.on_channel(ctx)
            except Exception as exc:
                log.warning("%s on_channel: %s", b.name, exc)
                reply = None
            if reply:
                self._chan_last[idx] = time.time()
                await self.send_channel(idx, reply, by=b)
                return

    # ---- helpers -------------------------------------------------------------------------
    async def note(self, text: str) -> None:
        await self.manager.note(text)

    def status(self) -> dict:
        return {"id": self.device["id"], "name": self.name, "connected": self.connected,
                "radio": self.self_info.get("name"), "radio_pubkey": self.self_info.get("public_key"),
                "error": self.error}

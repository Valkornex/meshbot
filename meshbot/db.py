"""SQLite storage: members of the private map, nodes seen on the mesh, and position history."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    pubkey   TEXT PRIMARY KEY,          -- full public key, hex
    label    TEXT NOT NULL,             -- name shown on the map
    color    TEXT NOT NULL DEFAULT '#e4572e',
    added    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS nodes (      -- every contact the radio knows: repeaters give approximate positions
    pubkey   TEXT PRIMARY KEY,
    name     TEXT,
    type     INTEGER,                   -- 1 companion, 2 repeater, 3 room, 4 sensor
    lat      REAL,
    lon      REAL,
    last_advert INTEGER,
    out_path TEXT,                      -- route from the bot to this node, hex
    out_hops INTEGER,                   -- -1 unknown, 0 direct
    out_hash_len INTEGER,
    updated  INTEGER
);
CREATE TABLE IF NOT EXISTS positions (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    pubkey   TEXT NOT NULL,
    ts       INTEGER NOT NULL,
    lat      REAL NOT NULL,
    lon      REAL NOT NULL,
    source   TEXT NOT NULL,             -- gps | advert | repeater | home
    accuracy_m INTEGER,                 -- rough error radius
    via      TEXT,                      -- repeater name the position was inferred from
    hops     INTEGER
);
CREATE INDEX IF NOT EXISTS positions_by_member ON positions(pubkey, ts);
CREATE TABLE IF NOT EXISTS log (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    ts    INTEGER NOT NULL,
    text  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS devices (    -- companion radios the bots talk through
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    transport   TEXT NOT NULL,          -- serial | tcp
    serial_port TEXT,
    tcp_host    TEXT,
    tcp_port    INTEGER,
    created     INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS bots (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    type      TEXT NOT NULL,            -- locator | assistant | sentinel | schedule
    device_id INTEGER,                  -- NULL: not on any radio yet
    enabled   INTEGER NOT NULL DEFAULT 1,
    settings  TEXT NOT NULL DEFAULT '{}',
    created   INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS kv (         -- small settings: admins, web password hash, session secret
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class Store:
    def __init__(self, path: str) -> None:
        self._con = sqlite3.connect(path, check_same_thread=False)
        self._con.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._con.executescript(SCHEMA)

    def _q(self, sql: str, args: tuple = ()) -> list[dict[str, Any]]:
        with self._lock:
            cur = self._con.execute(sql, args)
            self._con.commit()
            return [dict(r) for r in cur.fetchall()]

    # ---- members -------------------------------------------------------------------------
    def members(self) -> list[dict[str, Any]]:
        return self._q("SELECT * FROM members ORDER BY label")

    def member(self, pubkey: str) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM members WHERE pubkey = ?", (pubkey,))
        return rows[0] if rows else None

    def add_member(self, pubkey: str, label: str, color: str) -> None:
        self._q("INSERT OR REPLACE INTO members(pubkey, label, color, added) VALUES (?,?,?,?)",
                (pubkey, label, color, int(time.time())))

    def remove_member(self, pubkey: str) -> None:
        self._q("DELETE FROM members WHERE pubkey = ?", (pubkey,))

    # ---- nodes ---------------------------------------------------------------------------
    def upsert_node(self, c: dict[str, Any]) -> None:
        lat, lon = c.get("adv_lat"), c.get("adv_lon")
        if lat == 0 and lon == 0:
            lat = lon = None
        self._q(
            """INSERT INTO nodes(pubkey, name, type, lat, lon, last_advert, out_path, out_hops, out_hash_len, updated)
               VALUES (?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(pubkey) DO UPDATE SET name=excluded.name, type=excluded.type, lat=excluded.lat,
                 lon=excluded.lon, last_advert=excluded.last_advert, out_path=excluded.out_path,
                 out_hops=excluded.out_hops, out_hash_len=excluded.out_hash_len, updated=excluded.updated""",
            (c["public_key"], c.get("adv_name"), c.get("type"), lat, lon, c.get("last_advert"),
             c.get("out_path", ""), c.get("out_path_len", -1), c.get("out_path_hash_len", -1), int(time.time())),
        )

    def node(self, pubkey: str) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM nodes WHERE pubkey = ?", (pubkey,))
        return rows[0] if rows else None

    def nodes(self) -> list[dict[str, Any]]:
        return self._q("SELECT * FROM nodes")

    def nodes_by_prefix(self, prefix: str) -> list[dict[str, Any]]:
        return self._q("SELECT * FROM nodes WHERE pubkey LIKE ?", (prefix.lower() + "%",))

    # ---- positions -----------------------------------------------------------------------
    def add_position(self, pubkey: str, lat: float, lon: float, source: str,
                     accuracy_m: int | None = None, via: str | None = None, hops: int | None = None) -> dict:
        row = dict(pubkey=pubkey, ts=int(time.time()), lat=lat, lon=lon, source=source,
                   accuracy_m=accuracy_m, via=via, hops=hops)
        self._q("INSERT INTO positions(pubkey, ts, lat, lon, source, accuracy_m, via, hops) VALUES (?,?,?,?,?,?,?,?)",
                tuple(row.values()))
        return row

    def last_position(self, pubkey: str) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM positions WHERE pubkey = ? ORDER BY ts DESC LIMIT 1", (pubkey,))
        return rows[0] if rows else None

    def track(self, pubkey: str, since: int) -> list[dict[str, Any]]:
        return self._q("SELECT ts, lat, lon, source, accuracy_m, via FROM positions "
                       "WHERE pubkey = ? AND ts >= ? ORDER BY ts", (pubkey, since))

    # ---- log -----------------------------------------------------------------------------
    def log(self, text: str) -> dict:
        row = dict(ts=int(time.time()), text=text)
        self._q("INSERT INTO log(ts, text) VALUES (?,?)", (row["ts"], text))
        self._q("DELETE FROM log WHERE id < (SELECT MAX(id) - 500 FROM log)")
        return row

    def recent_log(self, n: int = 50) -> list[dict[str, Any]]:
        return self._q("SELECT ts, text FROM log ORDER BY id DESC LIMIT ?", (n,))

    # ---- devices -------------------------------------------------------------------------
    def devices(self) -> list[dict[str, Any]]:
        return self._q("SELECT * FROM devices ORDER BY id")

    def device(self, did: int) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM devices WHERE id = ?", (did,))
        return rows[0] if rows else None

    def save_device(self, d: dict[str, Any]) -> int:
        vals = (d["name"], d["transport"], d.get("serial_port"), d.get("tcp_host"), d.get("tcp_port"))
        if d.get("id"):
            self._q("UPDATE devices SET name=?, transport=?, serial_port=?, tcp_host=?, tcp_port=? WHERE id=?", vals + (d["id"],))
            return int(d["id"])
        with self._lock:
            cur = self._con.execute("INSERT INTO devices(name, transport, serial_port, tcp_host, tcp_port, created) "
                                    "VALUES (?,?,?,?,?,?)", vals + (int(time.time()),))
            self._con.commit()
            return int(cur.lastrowid)

    def delete_device(self, did: int) -> None:
        self._q("UPDATE bots SET device_id = NULL WHERE device_id = ?", (did,))
        self._q("DELETE FROM devices WHERE id = ?", (did,))

    # ---- bots ----------------------------------------------------------------------------
    @staticmethod
    def _bot(row: dict[str, Any]) -> dict[str, Any]:
        row["settings"] = json.loads(row.get("settings") or "{}")
        row["enabled"] = bool(row["enabled"])
        return row

    def bots(self) -> list[dict[str, Any]]:
        return [self._bot(r) for r in self._q("SELECT * FROM bots ORDER BY id")]

    def bot(self, bid: int) -> dict[str, Any] | None:
        rows = self._q("SELECT * FROM bots WHERE id = ?", (bid,))
        return self._bot(rows[0]) if rows else None

    def save_bot(self, b: dict[str, Any]) -> int:
        vals = (b["name"], b["type"], b.get("device_id"), int(bool(b.get("enabled", True))),
                json.dumps(b.get("settings") or {}, ensure_ascii=False))
        if b.get("id"):
            self._q("UPDATE bots SET name=?, type=?, device_id=?, enabled=?, settings=? WHERE id=?", vals + (b["id"],))
            return int(b["id"])
        with self._lock:
            cur = self._con.execute("INSERT INTO bots(name, type, device_id, enabled, settings, created) VALUES (?,?,?,?,?,?)",
                                    vals + (int(time.time()),))
            self._con.commit()
            return int(cur.lastrowid)

    def delete_bot(self, bid: int) -> None:
        self._q("DELETE FROM bots WHERE id = ?", (bid,))

    # ---- small settings ------------------------------------------------------------------
    def get(self, key: str, default: Any = None) -> Any:
        rows = self._q("SELECT value FROM kv WHERE key = ?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def put(self, key: str, value: Any) -> None:
        self._q("INSERT OR REPLACE INTO kv(key, value) VALUES (?,?)", (key, json.dumps(value)))

    def last_seen(self, pubkey: str) -> int | None:
        """Last time we heard anything of a node: a position or an advert."""
        p = self.last_position(pubkey)
        n = self.node(pubkey)
        ts = [t for t in ((p or {}).get("ts"), (n or {}).get("last_advert")) if t]
        return max(ts) if ts else None

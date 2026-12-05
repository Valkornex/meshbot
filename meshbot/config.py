"""Settings, read from config.json next to the project (see config.example.json)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Config:
    # How the bot reaches its radio: "serial" (USB) or "tcp" (WiFi companion).
    transport: str = "serial"
    serial_port: str = "COM4"
    tcp_host: str = ""
    tcp_port: int = 5000

    # How often to ask each member for its location, in seconds. Each request costs airtime
    # on the whole mesh, so keep it at 10 minutes or more.
    poll_interval_s: int = 900
    # Wait between two members inside one round, so requests don't pile up on the air.
    poll_gap_s: int = 20

    # Web map.
    web_host: str = "127.0.0.1"
    web_port: int = 8080

    # Location of the bot's home, used for members heard directly (zero hops).
    home_lat: float | None = None
    home_lon: float | None = None

    db_path: str = str(ROOT / "data" / "meshbot.db")

    # Keys that were actually written in config.json (filled by load()).
    file_keys: set = field(default_factory=set)

    # Public keys (hex, full or a prefix of at least 12 characters) allowed to send commands by DM.
    admins: list[str] = field(default_factory=list)


def load(path: Path | None = None) -> Config:
    path = path or Path(os.environ.get("MESHBOT_CONFIG") or ROOT / "config.json")
    cfg = Config()
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        cfg.file_keys = {k for k in data if not k.startswith("_")}
        for key, value in data.items():
            if key.startswith("_"):
                continue
            if not hasattr(cfg, key) or key == "file_keys":
                raise ValueError(f"config.json: unknown setting {key!r}")
            setattr(cfg, key, value)
    # Environment overrides, for Docker and service installs.
    if os.environ.get("MESHBOT_HOST"):
        cfg.web_host = os.environ["MESHBOT_HOST"]
    if os.environ.get("MESHBOT_PORT"):
        cfg.web_port = int(os.environ["MESHBOT_PORT"])
    if os.environ.get("MESHBOT_DATA"):
        cfg.db_path = str(Path(os.environ["MESHBOT_DATA"]) / "meshbot.db")
    Path(cfg.db_path).parent.mkdir(parents=True, exist_ok=True)
    return cfg

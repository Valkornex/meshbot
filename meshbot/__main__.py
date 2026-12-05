"""Start with:  python -m meshbot"""
import logging

import uvicorn

from .config import load

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("meshcore").setLevel(logging.WARNING)

cfg = load()
uvicorn.run("meshbot.web:app", host=cfg.web_host, port=cfg.web_port, log_level="warning")

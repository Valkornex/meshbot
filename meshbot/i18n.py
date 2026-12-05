"""One language per install, chosen by whoever runs it: the pages, the log and what the bots send."""
from __future__ import annotations

LANGS = ("ro", "en")
_lang = "ro"


def set_lang(lang: str | None) -> str:
    global _lang
    _lang = lang if lang in LANGS else "ro"
    return _lang


def lang() -> str:
    return _lang


def tr(ro: str, en: str) -> str:
    """The Romanian and English text side by side, so the two never drift apart."""
    return en if _lang == "en" else ro

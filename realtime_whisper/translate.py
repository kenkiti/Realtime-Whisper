"""Argos Translate en->ja wrapper.

Argos state is kept inside the local ``.state`` directory (via ``XDG_*`` and
``ARGOS_PACKAGES_DIR`` environment variables) so the app stays portable. The
environment is configured on import, before ``argostranslate`` is ever loaded.
"""

from __future__ import annotations

import logging
import os
import threading
from typing import Callable

from .config import ARGOS_CACHE_DIR, ARGOS_CONFIG_DIR, ARGOS_DATA_DIR


def configure_argos_env() -> None:
    for key, value in {
        "XDG_DATA_HOME": str(ARGOS_DATA_DIR.parent),
        "XDG_CONFIG_HOME": str(ARGOS_CONFIG_DIR.parent),
        "XDG_CACHE_HOME": str(ARGOS_CACHE_DIR.parent),
        "ARGOS_PACKAGES_DIR": str(ARGOS_DATA_DIR / "packages"),
    }.items():
        os.environ[key] = value


configure_argos_env()


class ArgosTranslator:
    """Lazy, thread-safe en->ja translator backed by Argos Translate.

    ``status_cb`` receives short human-readable progress strings and must itself
    be safe to call from a worker thread (the UI's ``set_status`` is).
    """

    def __init__(self, logger: logging.Logger, status_cb: Callable[[str], None]) -> None:
        self.logger = logger
        self.status_cb = status_cb
        self.ready = False
        self._lock = threading.Lock()

    def ensure_ready(self) -> None:
        """Install the en->ja package if needed. Raises on failure."""
        with self._lock:
            if self.ready:
                return
            try:
                import argostranslate.package as argos_package  # type: ignore
            except Exception as exc:
                raise RuntimeError(f"argostranslate is not installed: {exc}") from exc
            self.status_cb("Argos en→ja model preparing...")
            try:
                for pkg in argos_package.get_installed_packages():
                    if getattr(pkg, "from_code", None) == "en" and getattr(pkg, "to_code", None) == "ja":
                        self.ready = True
                        self.status_cb("Argos en→ja ready")
                        return
            except Exception:
                pass
            argos_package.update_package_index()
            target = None
            for pkg in argos_package.get_available_packages():
                if getattr(pkg, "from_code", None) == "en" and getattr(pkg, "to_code", None) == "ja":
                    target = pkg
                    break
            if target is None:
                raise RuntimeError("Argos en->ja package not found")
            archive = target.download()
            argos_package.install_from_path(archive)
            self.ready = True
            self.status_cb("Argos en→ja ready")

    def translate_text(self, text: str) -> str:
        import argostranslate.translate as argos_translate  # type: ignore

        return argos_translate.translate(text, "en", "ja").strip()

    def mark_unavailable(self) -> None:
        self.ready = False

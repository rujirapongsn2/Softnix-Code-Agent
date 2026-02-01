from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path

from softnix_code_agent import SOFTNIX_ROOT


class GlobalPath:
    def __init__(self, resolver: Callable[[], Path]) -> None:
        self._resolver = resolver

    @property
    def path(self) -> Path:
        return self._resolver()


_DEFAULT_SOFTNIX_HOME = Path.home() / ".softnix"


def _get_softnix_home() -> Path:
    if softnix_home := os.getenv("SOFTNIX_HOME"):
        return Path(softnix_home).expanduser().resolve()
    return _DEFAULT_SOFTNIX_HOME


SOFTNIX_HOME = GlobalPath(_get_softnix_home)
GLOBAL_CONFIG_FILE = GlobalPath(lambda: SOFTNIX_HOME.path / "config.toml")
GLOBAL_ENV_FILE = GlobalPath(lambda: SOFTNIX_HOME.path / ".env")
GLOBAL_TOOLS_DIR = GlobalPath(lambda: SOFTNIX_HOME.path / "tools")
GLOBAL_SKILLS_DIR = GlobalPath(lambda: SOFTNIX_HOME.path / "skills")
GLOBAL_AGENTS_DIR = GlobalPath(lambda: SOFTNIX_HOME.path / "agents")
SESSION_LOG_DIR = GlobalPath(lambda: SOFTNIX_HOME.path / "logs" / "session")
TRUSTED_FOLDERS_FILE = GlobalPath(lambda: SOFTNIX_HOME.path / "trusted_folders.toml")
LOG_DIR = GlobalPath(lambda: SOFTNIX_HOME.path / "logs")
LOG_FILE = GlobalPath(lambda: SOFTNIX_HOME.path / "softnix.log")

DEFAULT_TOOL_DIR = GlobalPath(lambda: SOFTNIX_ROOT / "core" / "tools" / "builtins")

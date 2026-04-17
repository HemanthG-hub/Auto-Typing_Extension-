from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    hotkey: str = "<ctrl>+<shift>+v"
    stop_hotkey: str = "<ctrl>+<shift>+x"
    toggle_hotkey: str = "<ctrl>+<shift>+b"
    chars_per_second: float = 18.0
    enter_after: bool = False
    max_chars: int = 20_000
    normalize_newlines: bool = True
    hotkey_debounce_ms: int = 400
    start_typing_delay_ms: int = 180

    @property
    def delay_per_char_seconds(self) -> float:
        cps = float(self.chars_per_second)
        if cps <= 0:
            return 0.0
        return 1.0 / cps


def load_config(config_path: Path) -> AppConfig:
    if not config_path.exists():
        return AppConfig()

    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return AppConfig()

    def get(key: str, default):
        val = raw.get(key, default)
        return default if val is None else val

    try:
        return AppConfig(
            hotkey=str(get("hotkey", AppConfig.hotkey)),
            stop_hotkey=str(get("stop_hotkey", AppConfig.stop_hotkey)),
            toggle_hotkey=str(get("toggle_hotkey", AppConfig.toggle_hotkey)),
            chars_per_second=float(get("chars_per_second", AppConfig.chars_per_second)),
            enter_after=bool(get("enter_after", AppConfig.enter_after)),
            max_chars=int(get("max_chars", AppConfig.max_chars)),
            normalize_newlines=bool(get("normalize_newlines", AppConfig.normalize_newlines)),
            hotkey_debounce_ms=int(get("hotkey_debounce_ms", AppConfig.hotkey_debounce_ms)),
            start_typing_delay_ms=int(get("start_typing_delay_ms", AppConfig.start_typing_delay_ms)),
        )
    except Exception:
        return AppConfig()


from __future__ import annotations

import sys
import threading
from dataclasses import dataclass
from typing import Callable

from pynput import keyboard


@dataclass(frozen=True)
class HotkeyBindings:
    type_hotkey: str
    stop_hotkey: str
    toggle_hotkey: str


def _parse_hotkey_tokens(hotkey: str) -> list[str]:
    # Accept formats like "<ctrl>+<shift>+v"
    return [t.strip().lower() for t in hotkey.split("+") if t.strip()]


def _token_to_key(token: str):
    # Returns a pynput Key or KeyCode
    if token in ("<ctrl>", "<control>"):
        return keyboard.Key.ctrl
    if token == "<shift>":
        return keyboard.Key.shift
    if token == "<alt>":
        return keyboard.Key.alt
    if token in ("<cmd>", "<win>", "<super>"):
        return keyboard.Key.cmd

    # single character (letters, numbers, punctuation)
    if len(token) == 1:
        return keyboard.KeyCode.from_char(token)

    # Support a few common named keys
    named = {
        "<space>": keyboard.Key.space,
        "<enter>": keyboard.Key.enter,
        "<tab>": keyboard.Key.tab,
        "<esc>": keyboard.Key.esc,
        "<backspace>": keyboard.Key.backspace,
    }
    return named.get(token)


class ChordHotkeyListener:
    """
    Global hotkey listener that triggers ONCE per chord press.
    It will not retrigger until at least one chord key is released.

    This avoids duplicate callbacks that can happen with some hotkey setups.
    Runs in its own thread to keep the app background-friendly.
    """

    def __init__(
        self,
        bindings: HotkeyBindings,
        on_type: Callable[[], None],
        on_stop: Callable[[], None],
        on_toggle: Callable[[], None],
    ) -> None:
        self._bindings = bindings
        self._on_type = on_type
        self._on_stop = on_stop
        self._on_toggle = on_toggle
        self._thread: threading.Thread | None = None
        self._listener: keyboard.Listener | None = None
        self._pressed: set[object] = set()

        self._type_keys = self._build_keyset(bindings.type_hotkey)
        self._stop_keys = self._build_keyset(bindings.stop_hotkey)
        self._toggle_keys = self._build_keyset(bindings.toggle_hotkey)

        self._type_armed = True
        self._stop_armed = True
        self._toggle_armed = True

    def _build_keyset(self, hotkey: str) -> set[object]:
        if not hotkey:
            return set()
        keys: set[object] = set()
        for token in _parse_hotkey_tokens(hotkey):
            k = _token_to_key(token)
            if k is not None:
                keys.add(k)
        return keys

    def start(self) -> None:
        def on_press(key) -> None:
            self._pressed.add(key)
            self._check()

        def on_release(key) -> None:
            self._pressed.discard(key)
            # Re-arm when chord is no longer held.
            if self._type_keys and not self._type_keys.issubset(self._pressed):
                self._type_armed = True
            if self._stop_keys and not self._stop_keys.issubset(self._pressed):
                self._stop_armed = True
            if self._toggle_keys and not self._toggle_keys.issubset(self._pressed):
                self._toggle_armed = True

        self._listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        self._thread = threading.Thread(target=self._listener.run, daemon=True)
        self._thread.start()

    def _check(self) -> None:
        if self._type_armed and self._type_keys and self._type_keys.issubset(self._pressed):
            self._type_armed = False
            self._on_type()
        if self._stop_armed and self._stop_keys and self._stop_keys.issubset(self._pressed):
            self._stop_armed = False
            self._on_stop()
        if self._toggle_armed and self._toggle_keys and self._toggle_keys.issubset(self._pressed):
            self._toggle_armed = False
            self._on_toggle()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()


def _to_keyboard_hotkey(hotkey: str) -> str:
    """
    Convert "<ctrl>+<shift>+v" into "ctrl+shift+v" for the `keyboard` module.
    """
    tokens = _parse_hotkey_tokens(hotkey)
    out: list[str] = []
    for t in tokens:
        if t in ("<ctrl>", "<control>"):
            out.append("ctrl")
        elif t == "<shift>":
            out.append("shift")
        elif t == "<alt>":
            out.append("alt")
        elif t in ("<win>", "<cmd>", "<super>"):
            out.append("windows")
        elif len(t) == 1:
            out.append(t)
        else:
            # best-effort strip angle brackets: "<tab>" -> "tab"
            out.append(t.strip("<>"))
    return "+".join(out)


class WindowsKeyboardHotkeyListener:
    """
    Windows hotkey listener using the `keyboard` module.
    This backend is typically the most reliable about firing only once.
    """

    def __init__(
        self,
        bindings: HotkeyBindings,
        on_type: Callable[[], None],
        on_stop: Callable[[], None],
        on_toggle: Callable[[], None],
    ) -> None:
        self._bindings = bindings
        self._on_type = on_type
        self._on_stop = on_stop
        self._on_toggle = on_toggle
        self._thread: threading.Thread | None = None
        self._kb = None

    def start(self) -> None:
        import keyboard as kb  # type: ignore

        self._kb = kb

        def run() -> None:
            if self._bindings.type_hotkey:
                kb.add_hotkey(_to_keyboard_hotkey(self._bindings.type_hotkey), self._on_type, trigger_on_release=True)
            if self._bindings.stop_hotkey:
                kb.add_hotkey(_to_keyboard_hotkey(self._bindings.stop_hotkey), self._on_stop, trigger_on_release=True)
            if self._bindings.toggle_hotkey:
                kb.add_hotkey(_to_keyboard_hotkey(self._bindings.toggle_hotkey), self._on_toggle, trigger_on_release=True)
            kb.wait()  # keep thread alive

        self._thread = threading.Thread(target=run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._kb is not None:
            try:
                self._kb.unhook_all_hotkeys()
            except Exception:
                pass


def create_hotkey_listener(
    bindings: HotkeyBindings,
    on_type: Callable[[], None],
    on_stop: Callable[[], None],
    on_toggle: Callable[[], None],
):
    """
    Choose the best hotkey backend for the current OS.
    """
    if sys.platform.startswith("win"):
        try:
            import keyboard as _  # type: ignore

            return WindowsKeyboardHotkeyListener(bindings, on_type, on_stop, on_toggle)
        except Exception:
            return ChordHotkeyListener(bindings, on_type, on_stop, on_toggle)

    return ChordHotkeyListener(bindings, on_type, on_stop, on_toggle)


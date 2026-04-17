from __future__ import annotations

import random
import sys
import threading
import time
from dataclasses import dataclass

from pynput.keyboard import Controller, Key, KeyCode


@dataclass(frozen=True)
class TypeOptions:
    delay_per_char_seconds: float
    enter_after: bool
    max_chars: int
    normalize_newlines: bool
    jitter_fraction: float = 0.20


class TypingController:
    """
    Simulates human-like typing by emitting real key events (not paste).
    Supports an "abort" signal that can stop long typing mid-stream.
    """

    def __init__(self) -> None:
        self._kbd = Controller()
        self._abort = threading.Event()
        self._enabled = threading.Event()
        self._enabled.set()
        self._win_sendinput = None

        # Prefer Unicode SendInput on Windows (layout-independent).
        if sys.platform.startswith("win"):
            try:
                from app import win_sendinput

                self._win_sendinput = win_sendinput
            except Exception:
                self._win_sendinput = None

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            self._enabled.set()
        else:
            self._enabled.clear()

    def is_enabled(self) -> bool:
        return self._enabled.is_set()

    def abort(self) -> None:
        self._abort.set()

    def clear_abort(self) -> None:
        self._abort.clear()

    def _sleep_with_jitter(self, base: float, jitter_fraction: float) -> None:
        if base <= 0:
            return
        jitter = base * jitter_fraction
        delay = max(0.0, random.uniform(base - jitter, base + jitter))
        time.sleep(delay)

    def type_text(self, text: str, opts: TypeOptions) -> tuple[bool, str]:
        """
        Returns (ok, message). If aborted, ok=False with message.
        """
        if not self.is_enabled():
            return False, "Typing is disabled."

        self.clear_abort()

        if opts.normalize_newlines:
            text = (
                text.replace("\r\n", "\n")
                .replace("\r", "\n")
                .replace("\u2028", "\n")  # line separator
                .replace("\u2029", "\n")  # paragraph separator
                .replace("\x0b", "\n")  # vertical tab
                .replace("\x0c", "\n")  # form feed
            )

        if opts.max_chars > 0 and len(text) > opts.max_chars:
            text = text[: opts.max_chars]

        # Windows path: Unicode SendInput for reliable text injection.
        if self._win_sendinput is not None:
            ws = self._win_sendinput
            for ch in text:
                if self._abort.is_set():
                    return False, "Typing aborted."
                if not self.is_enabled():
                    return False, "Typing disabled."

                if ch == "\n" or ch == "\r":
                    ws.send_vk(ws.VK_RETURN)
                elif ch == "\t":
                    ws.send_vk(ws.VK_TAB)
                else:
                    ws.send_unicode_char(ch)

                self._sleep_with_jitter(opts.delay_per_char_seconds, opts.jitter_fraction)

            if opts.enter_after:
                if self._abort.is_set():
                    return False, "Typing aborted."
                ws.send_vk(ws.VK_RETURN)

            return True, "Typed successfully."

        for ch in text:
            if self._abort.is_set():
                return False, "Typing aborted."
            if not self.is_enabled():
                return False, "Typing disabled."

            if ch == "\n" or ch == "\r":
                self._kbd.press(Key.enter)
                self._kbd.release(Key.enter)
            elif ch == "\t":
                self._kbd.press(Key.tab)
                self._kbd.release(Key.tab)
            else:
                # Avoid Controller.type() on Windows: some environments/apps can
                # duplicate characters. A direct press+release per character is
                # more predictable.
                kc = KeyCode.from_char(ch)
                self._kbd.press(kc)
                self._kbd.release(kc)

            self._sleep_with_jitter(opts.delay_per_char_seconds, opts.jitter_fraction)

        if opts.enter_after:
            if self._abort.is_set():
                return False, "Typing aborted."
            self._kbd.press(Key.enter)
            self._kbd.release(Key.enter)

        return True, "Typed successfully."


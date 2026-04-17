from __future__ import annotations

from dataclasses import dataclass

import pyperclip


@dataclass(frozen=True)
class ClipboardResult:
    ok: bool
    text: str = ""
    error: str = ""


def read_clipboard_text() -> ClipboardResult:
    """
    Returns clipboard content as text if available.
    - Empty clipboard -> ok=False
    - Non-text clipboard content -> ok=False (pyperclip raises)
    """
    try:
        text = pyperclip.paste()
    except Exception as e:
        return ClipboardResult(ok=False, error=f"Clipboard is not text or unavailable: {e}")

    if not isinstance(text, str):
        return ClipboardResult(ok=False, error="Clipboard content is not text.")

    if text == "":
        return ClipboardResult(ok=False, error="Clipboard is empty.")

    return ClipboardResult(ok=True, text=text)


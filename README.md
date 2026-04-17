# Clipboard Auto-Typer (Global Hotkey)

A lightweight background app that **types your clipboard text** into the currently focused window when you press a global shortcut (default: **Ctrl+Shift+V**). It simulates **real keystrokes** (character-by-character), not a paste.

## Install

From `c:\Users\Hemanth G\OneDrive\Desktop\extension`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Configure

Copy the example config:

```bash
copy config.example.json config.json
```

Example `config.json`:

```json
{
  "hotkey": "<ctrl>+<shift>+v",
  "stop_hotkey": "<ctrl>+<shift>+x",
  "toggle_hotkey": "<ctrl>+<shift>+b",
  "chars_per_second": 18,
  "enter_after": false,
  "max_chars": 20000,
  "normalize_newlines": true
}
```

Hotkey format is `pynput`'s global hotkey syntax (examples):
- `<ctrl>+<shift>+v`
- `<alt>+<shift>+t`
- `<cmd>+<shift>+v` (macOS)

## Run

```bash
python main.py
```

Then:
- Copy some text
- Focus any app (Notepad, browser input, editor)
- Press your hotkey (**Ctrl+Shift+V** by default)

## Behavior / Edge Cases

- **Empty clipboard**: no typing; prints a short message to stdout.
- **Non-text clipboard**: no typing; prints a short message to stdout.
- **Very long text**: clipped to `max_chars` (default 20,000) to avoid runaway typing.
- **Stop hotkey**: aborts the current typing run.
- **Toggle hotkey**: enables/disables typing globally.

## Notes

- This app types into the **currently active** window. Make sure your cursor is in an input field.
- Some apps with elevated permissions may block synthetic input unless you run the app with similar permissions.
- On Windows, the app prefers the `keyboard` library for keystroke injection (more reliable in apps like Notepad). If `keyboard` can’t load, it falls back to `pynput`.


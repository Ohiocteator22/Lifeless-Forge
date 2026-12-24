# forge/gui/helpers.py
"""Small shared utilities for the Forge GUI."""
import os
import tkinter as tk


def post(root: tk.Widget, fn) -> None:
    """Run fn on the Tk main loop thread.

    Worker threads must never touch widgets directly; they wrap every UI
    update in post(root, lambda: ...).
    """
    try:
        root.after(0, fn)
    except tk.TclError:
        pass  # window already closed


def log_to(text_widget: tk.Text, message: str) -> None:
    """Append a line to a readonly log Text widget (main thread only)."""
    text_widget.configure(state="normal")
    text_widget.insert("end", message + "\n")
    text_widget.see("end")
    text_widget.configure(state="disabled")


def handle_drop(event, var: tk.Variable) -> None:
    """Handle drag-and-drop for tkinterdnd2, unquoting spaced paths."""
    raw = event.data
    if raw.startswith("{") and raw.endswith("}"):
        raw = raw[1:-1]
    parts = [p for p in raw.replace("}{", "}\n{").split("\n")]
    paths = []
    for part in parts:
        part = part.strip().strip("{}")
        if part:
            paths.append(part)
    if paths:
        var.set(paths[0])


def center_window(win: tk.Misc, width: int = None, height: int = None) -> None:
    """Center a window on the screen (optionally resizing it first)."""
    win.update_idletasks()
    w = width or win.winfo_width()
    h = height or win.winfo_height()
    x = (win.winfo_screenwidth() - w) // 2
    y = max(0, (win.winfo_screenheight() - h) // 3)
    win.geometry(f"{w}x{h}+{x}+{y}")

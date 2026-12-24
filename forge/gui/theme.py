# forge/gui/theme.py
"""Colour palettes and ttk style configuration for the Forge GUI."""
import tkinter as tk
from tkinter import ttk
import tkinter.font as tkfont

DARK = {
    "bg":       "#202124",   # window background
    "fg":       "#e8eaed",   # primary text
    "card":     "#2a2c30",   # labelframe / panel background
    "card_fg":  "#e8eaed",
    "entry":    "#17181a",   # entry / text widget background
    "entry_fg": "#e8eaed",
    "log_bg":   "#141517",
    "log_fg":   "#c9d1d9",
    "accent":   "#4f8cff",   # primary action
    "accent_fg": "#ffffff",
    "muted":    "#9aa0a6",   # secondary text
    "border":   "#3c4043",
    "select":   "#2f4a77",
}

LIGHT = {
    "bg":       "#f4f5f7",
    "fg":       "#202124",
    "card":     "#ffffff",
    "card_fg":  "#202124",
    "entry":    "#ffffff",
    "entry_fg": "#202124",
    "log_bg":   "#1e1f22",
    "log_fg":   "#c9d1d9",
    "accent":   "#1a73e8",
    "accent_fg": "#ffffff",
    "muted":    "#5f6368",
    "border":   "#dadce0",
    "select":   "#cfe0fb",
}


def get_colors(dark_mode: bool) -> dict:
    """Return the colour palette for the requested mode."""
    return dict(DARK if dark_mode else LIGHT)


def mono_font(widget: tk.Widget) -> tuple:
    """Pick the best available monospace font for log panes."""
    for name in ("Consolas", "SF Mono", "DejaVu Sans Mono", "Menlo", "Courier New"):
        try:
            if name.lower().replace(" ", "") in tkfont.families().lower():
                return (name, 9)
        except Exception:
            continue
    return ("TkFixedFont", 9)


def apply_theme(root: tk.Widget, dark_mode: bool) -> None:
    """Apply palette to ttk styles and recolor classic (non-ttk) widgets."""
    colors = get_colors(dark_mode)
    style = ttk.Style()

    style.configure(".", background=colors["bg"], foreground=colors["fg"],
                    bordercolor=colors["border"], lightcolor=colors["card"],
                    darkcolor=colors["card"], troughcolor=colors["entry"],
                    focuscolor=colors["accent"], selectbackground=colors["select"])

    style.configure("TFrame", background=colors["bg"])
    style.configure("Card.TLabelframe", background=colors["card"],
                    bordercolor=colors["border"], relief="solid")
    style.configure("Card.TLabelframe.Label", background=colors["card"],
                    foreground=colors["muted"], font=("TkDefaultFont", 9, "bold"))
    style.configure("Card.TFrame", background=colors["card"])
    style.configure("Card.TLabel", background=colors["card"], foreground=colors["card_fg"])
    style.configure("Card.TCheckbutton", background=colors["card"], foreground=colors["card_fg"])
    style.configure("Card.TRadiobutton", background=colors["card"], foreground=colors["card_fg"])
    style.configure("Muted.TLabel", background=colors["bg"], foreground=colors["muted"])
    style.configure("TLabel", background=colors["bg"], foreground=colors["fg"])
    style.configure("TCheckbutton", background=colors["bg"], foreground=colors["fg"])
    style.configure("TRadiobutton", background=colors["bg"], foreground=colors["fg"])

    style.configure("TButton", padding=(12, 5))
    style.configure("Accent.TButton", foreground=colors["accent_fg"],
                    background=colors["accent"], padding=(16, 6), borderwidth=0)
    style.map("Accent.TButton",
              background=[("disabled", colors["border"]), ("pressed", colors["accent"])],
              foreground=[("disabled", colors["muted"])])

    style.configure("TEntry", fieldbackground=colors["entry"], foreground=colors["entry_fg"],
                    insertcolor=colors["fg"], padding=3)
    style.configure("TCombobox", fieldbackground=colors["entry"], foreground=colors["entry_fg"],
                    arrowcolor=colors["fg"], padding=3)
    style.map("TCombobox", fieldbackground=[("readonly", colors["entry"])],
              foreground=[("readonly", colors["entry_fg"])])
    style.configure("TSpinbox", fieldbackground=colors["entry"], foreground=colors["entry_fg"],
                    arrowcolor=colors["fg"], padding=3)

    style.configure("TNotebook", background=colors["bg"], borderwidth=0)
    style.configure("TNotebook.Tab", padding=(18, 7), background=colors["bg"],
                    foreground=colors["muted"])
    style.map("TNotebook.Tab",
              background=[("selected", colors["card"])],
              foreground=[("selected", colors["fg"])])

    style.configure("Horizontal.TProgressbar", background=colors["accent"],
                    troughcolor=colors["entry"], borderwidth=0, thickness=6)

    style.configure("TSeparator", background=colors["border"])

    # Classic widgets (log Text, scrollbar troughs, menus)
    stack = [root]
    while stack:
        widget = stack.pop()
        if isinstance(widget, tk.Text):
            widget.configure(bg=colors["log_bg"], fg=colors["log_fg"],
                             insertbackground=colors["log_fg"],
                             selectbackground=colors["select"],
                             relief="flat", padx=8, pady=6)
        elif isinstance(widget, (tk.Canvas, tk.Listbox)):
            try:
                widget.configure(bg=colors["card"], fg=colors["card_fg"])
            except tk.TclError:
                pass
        stack.extend(widget.winfo_children())

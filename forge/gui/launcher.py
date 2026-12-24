# forge/gui/launcher.py
"""Main window for the Lifeless-Forge GUI."""
import sys
import os
import tkinter as tk
from tkinter import ttk

from forge.config import load_config, save_config, detect_system_theme
from forge.gui.theme import get_colors, apply_theme
from forge.gui.tab_single import build_tab_single
from forge.gui.tab_batch import build_tab_batch
from forge.gui.tab_extract import build_tab_extract
from forge.gui.helpers import center_window

try:
    import sv_ttk
    HAS_SV_TTK = True
except ImportError:
    HAS_SV_TTK = False

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    HAS_DND = True
except ImportError:
    HAS_DND = False
    DND_FILES = None
    TkinterDnD = None

APP_TITLE = "Lifeless-Forge"
APP_SUBTITLE = "Compression toolkit – generate, compress & extract"


def _launch_gui():
    """Build and run the main window. (Import lazily via forge.__main__.)"""
    config = load_config()
    dark_pref = config.get("dark_mode", None)
    if dark_pref is None:
        dark_mode = bool(detect_system_theme())  # None -> False (light)
    else:
        dark_mode = bool(dark_pref)

    if HAS_DND:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    root.title(APP_TITLE)
    root.geometry("860x680")
    root.minsize(760, 600)

    try:
        icon_path = resource_path("app_icon.ico")
        root.iconbitmap(icon_path)
        root.iconbitmap(default=icon_path)
    except Exception:
        pass

    # ------------------------------------------------------------------ header
    header = ttk.Frame(root)
    header.pack(fill="x", padx=14, pady=(12, 6))

    title_box = ttk.Frame(header)
    title_box.pack(side="left")
    ttk.Label(title_box, text=f"⚙ {APP_TITLE}",
              font=("TkDefaultFont", 15, "bold")).pack(anchor="w")
    ttk.Label(title_box, text=APP_SUBTITLE,
              style="Muted.TLabel").pack(anchor="w")

    theme_btn = ttk.Button(header, text="🌙 Dark" if not dark_mode else "☀ Light")

    def set_mode(dark: bool):
        nonlocal dark_mode
        dark_mode = dark
        if HAS_SV_TTK:
            sv_ttk.set_theme("dark" if dark else "light")
        else:
            try:
                ttk.Style().theme_use("clam")
            except tk.TclError:
                pass
        apply_theme(root, dark)
        theme_btn.configure(text="🌙 Dark" if not dark else "☀ Light")

    def toggle():
        set_mode(not dark_mode)
        config["dark_mode"] = dark_mode
        save_config(config)

    theme_btn.configure(command=toggle)
    theme_btn.pack(side="right")

    # ------------------------------------------------------------------ tabs
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=14, pady=(0, 8))

    set_mode(dark_mode)  # style before children are built

    build_tab_single(nb, root, HAS_DND, DND_FILES)
    build_tab_batch(nb, root, HAS_DND, DND_FILES)
    build_tab_extract(nb, root, HAS_DND, DND_FILES)

    # ------------------------------------------------------------------ status bar
    status = ttk.Frame(root)
    status.pack(fill="x", padx=14, pady=(0, 8))
    ttk.Label(status, style="Muted.TLabel",
              text="Tip: drag & drop files onto the input fields · "
                   "v1.2.0").pack(side="left")

    center_window(root)
    root.mainloop()


def resource_path(relative_path: str) -> str:
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


# Public API: forge.gui.launch_gui (kept for backwards compatibility) and
# _launch_gui (used by forge.__main__ so tkinter is imported only when needed).
launch_gui = _launch_gui

# forge/gui/tab_extract.py
"""Extract tab – universal archive extraction with progress and log."""
import os
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from forge.core import extract_archive
from forge.utils import format_time
from forge.gui.helpers import post, log_to, handle_drop


def build_tab_extract(parent, root, has_dnd, dnd_files):
    tab = ttk.Frame(parent)
    parent.add(tab, text="Extract")

    archive_var = tk.StringVar()
    password_var = tk.StringVar()
    outdir_var = tk.StringVar()

    widgets = {}

    # ---------------------------------------------------------------- actions
    def _browse_archive():
        chosen = filedialog.askopenfilename(
            filetypes=[("Archives", "*.zip *.xz *.txz *.zst *.zstd *.lz4 *.br "
                        "*.tar *.tar.xz *.tar.zst *.tar.lz4 *.tar.br "
                        "*.pptx *.docx *.xlsx"), ("All files", "*.*")])
        if chosen:
            archive_var.set(chosen)

    def _start():
        archive = archive_var.get().strip()
        if not archive or not os.path.exists(archive):
            messagebox.showerror("Extract", f"Archive not found:\n{archive or '(empty)'}")
            return
        outdir = outdir_var.get().strip() or None
        password = password_var.get() or None

        def work():
            _set_busy(True)
            post(root, lambda: widgets["progress"].configure(mode="indeterminate"))
            post(root, lambda: widgets["progress"].start(12))
            log_to_later(f"▶ Extracting {os.path.basename(archive)} …")
            try:
                start = time.time()
                out_dir = extract_archive(archive, password, outdir)
                elapsed = time.time() - start
                log_to_later(f"✔ Extracted to: {out_dir} "
                             f"({format_time(elapsed)})")
            except Exception as e:
                log_to_later(f"✖ Error: {e}")
                post(root, lambda: messagebox.showerror("Extraction error", str(e)))
            finally:
                post(root, lambda: widgets["progress"].stop())
                post(root, lambda: widgets["progress"].configure(
                    mode="determinate", value=0))
                _set_busy(False)

        threading.Thread(target=work, daemon=True).start()

    def _set_busy(busy):
        post(root, lambda: widgets["extract_btn"].configure(
            state="disabled" if busy else "normal"))

    def log_to_later(msg):
        post(root, lambda: log_to(widgets["log"], msg))

    # ------------------------------------------------------------------ layout
    card = ttk.Labelframe(tab, text="Archive", style="Card.TLabelframe")
    card.pack(fill="x", padx=2, pady=(0, 8))
    card.columnconfigure(1, weight=1)

    ttk.Label(card, text="Archive", style="Card.TLabel").grid(
        row=0, column=0, sticky="w", padx=8, pady=4)
    archive_entry = ttk.Entry(card, textvariable=archive_var)
    archive_entry.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
    ttk.Button(card, text="Browse…", command=_browse_archive).grid(
        row=0, column=2, padx=8, pady=4)
    if has_dnd and dnd_files:
        archive_entry.drop_target_register(dnd_files)
        archive_entry.dnd_bind("<<Drop>>", lambda e: handle_drop(e, archive_var))
    ttk.Label(card, text="Supports ZIP, XZ, ZST, LZ4, BR, TAR*, Office "
                         "(PPTX/DOCX/XLSX)", style="Card.TLabel").grid(
        row=1, column=1, columnspan=2, sticky="w", padx=4)

    ttk.Label(card, text="Password", style="Card.TLabel").grid(
        row=2, column=0, sticky="w", padx=8, pady=4)
    ttk.Entry(card, textvariable=password_var, show="*", width=24).grid(
        row=2, column=1, sticky="w", padx=4, pady=4)

    ttk.Label(card, text="Output dir", style="Card.TLabel").grid(
        row=3, column=0, sticky="w", padx=8, pady=4)
    ttk.Entry(card, textvariable=outdir_var).grid(
        row=3, column=1, columnspan=2, sticky="ew", padx=4, pady=4)
    ttk.Label(card, text="Leave empty for <archive>_extracted",
              style="Card.TLabel").grid(
        row=4, column=1, columnspan=2, sticky="w", padx=4, pady=(0, 8))

    action = ttk.Frame(tab)
    action.pack(fill="x", pady=(2, 6))
    widgets["extract_btn"] = ttk.Button(action, text="Extract here",
                                        style="Accent.TButton", command=_start)
    widgets["extract_btn"].pack(side="left")
    widgets["progress"] = ttk.Progressbar(action, mode="determinate")
    widgets["progress"].pack(side="left", padx=12, fill="x", expand=True)

    widgets["log"] = tk.Text(tab, height=10, state="disabled", wrap="word")
    widgets["log"].pack(fill="both", expand=True, pady=(0, 2))

    return tab

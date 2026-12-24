# forge/gui/tab_batch.py
"""Batch tab – generate many archives from a size series or JSON config."""
import json
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from forge.core import generate_batch
from forge.utils import format_size, format_time
from forge.gui.helpers import post, log_to, handle_drop

ALGOS = ["deflate", "lzma", "zstd", "lz4", "brotli"]


def build_tab_batch(parent, root, has_dnd, dnd_files):
    tab = ttk.Frame(parent)
    parent.add(tab, text="Batch")

    # ------------------------------------------------------------------ vars
    mode_var = tk.StringVar(value="series")            # series | config
    series_var = tk.StringVar(value="10, 50, 100")
    config_path_var = tk.StringVar()
    output_pattern_var = tk.StringVar(value="batch_{size}.zip")
    input_path_var = tk.StringVar()
    pattern_var = tk.StringVar(value="A")
    format_var = tk.StringVar(value="zip")
    algo_var = tk.StringVar(value="deflate")
    password_var = tk.StringVar()

    widgets = {}

    # ---------------------------------------------------------------- actions
    def _browse_config():
        chosen = filedialog.askopenfilename(
            filetypes=[("JSON config", "*.json"), ("All files", "*.*")])
        if chosen:
            config_path_var.set(chosen)

    def _browse_input():
        chosen = filedialog.askopenfilename()
        if chosen:
            input_path_var.set(chosen)

    def _sync_mode():
        use_series = mode_var.get() == "series"
        widgets["series_entry"].configure(state="normal" if use_series else "disabled")
        widgets["config_entry"].configure(state="disabled" if use_series else "normal")
        widgets["config_btn"].configure(state="disabled" if use_series else "normal")

    def _build_tasks():
        tasks = []
        if mode_var.get() == "config":
            path = config_path_var.get().strip()
            if not path or not os.path.exists(path):
                raise ValueError(f"Batch config not found:\n{path}")
            with open(path, "r") as f:
                data = json.load(f)
            tasks = data if isinstance(data, list) else [data]
        else:
            sizes = [s.strip() for s in series_var.get().split(",") if s.strip()]
            if not sizes:
                raise ValueError("Enter at least one size, e.g. '10, 50, 1GB'.")
            from forge.utils import parse_size_string
            for s in sizes:
                size_mb = parse_size_string(s)
                name = output_pattern_var.get().replace("{size}", s)
                task = {"size": size_mb, "output": name,
                        "pattern": pattern_var.get() or "A",
                        "format": format_var.get(), "algo": algo_var.get()}
                if input_path_var.get().strip():
                    task["source"] = input_path_var.get().strip()
                tasks.append(task)
        for idx, task in enumerate(tasks):
            if not task.get("output"):
                task["output"] = output_pattern_var.get().replace(
                    "{size}", str(task.get("size", idx + 1)))
        return tasks

    def _start():
        try:
            tasks = _build_tasks()
        except (ValueError, json.JSONDecodeError) as e:
            messagebox.showerror("Batch", str(e))
            return

        password = password_var.get() or None
        if password:
            bad = [t for t in tasks if t.get("algo", algo_var.get()) != "deflate"]
            if bad:
                messagebox.showerror("Batch", "Encryption is only supported for "
                                              "ZIP (algo=deflate).")
                return
            for t in tasks:
                t["password"] = password

        def work():
            _set_busy(True)
            log_to_later(f"▶ Batch started – {len(tasks)} task(s)")
            results = []
            try:
                def progress(cur, total, msg):
                    post(root, lambda: widgets["progress"].configure(
                        maximum=total, value=cur + 1))
                    log_to_later(f"   [{cur + 1}/{total}] {msg}")
                results = generate_batch(tasks, progress_callback=progress)
            except Exception as e:
                log_to_later(f"✖ Error: {e}")
                post(root, lambda: messagebox.showerror("Batch error", str(e)))
                return
            finally:
                _set_busy(False)
                post(root, lambda: widgets["progress"].configure(value=0))
            log_to_later("── Summary ──")
            for r in results:
                log_to_later(f"   {os.path.basename(r['output'])}: "
                             f"{format_size(r['extracted_bytes'])} → "
                             f"{format_size(r['compressed_bytes'])} "
                             f"(ratio {r['ratio']:.2f}×, "
                             f"{format_time(r.get('time', 0))})")

        threading.Thread(target=work, daemon=True).start()

    def _set_busy(busy):
        post(root, lambda: widgets["run_btn"].configure(
            state="disabled" if busy else "normal"))

    def log_to_later(msg):
        post(root, lambda: log_to(widgets["log"], msg))

    # ------------------------------------------------------------------ layout
    def _card(title):
        card = ttk.Labelframe(tab, text=title, style="Card.TLabelframe")
        card.pack(fill="x", padx=2, pady=(0, 8))
        card.columnconfigure(1, weight=1)
        return card

    src = _card("Tasks")
    mode_row = ttk.Frame(src, style="Card.TFrame")
    mode_row.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 2))
    ttk.Radiobutton(mode_row, text="Size series", variable=mode_var,
                    value="series", style="Card.TRadiobutton",
                    command=_sync_mode).pack(side="left", padx=(0, 16))
    ttk.Radiobutton(mode_row, text="JSON config file", variable=mode_var,
                    value="config", style="Card.TRadiobutton",
                    command=_sync_mode).pack(side="left")

    ttk.Label(src, text="Sizes", style="Card.TLabel").grid(
        row=1, column=0, sticky="w", padx=8, pady=4)
    widgets["series_entry"] = ttk.Entry(src, textvariable=series_var)
    widgets["series_entry"].grid(row=1, column=1, columnspan=2,
                                 sticky="ew", padx=4, pady=4)

    ttk.Label(src, text="Config", style="Card.TLabel").grid(
        row=2, column=0, sticky="w", padx=8, pady=4)
    widgets["config_entry"] = ttk.Entry(src, textvariable=config_path_var)
    widgets["config_entry"].grid(row=2, column=1, sticky="ew", padx=4, pady=4)
    widgets["config_btn"] = ttk.Button(src, text="Browse…", command=_browse_config)
    widgets["config_btn"].grid(row=2, column=2, padx=8, pady=4)

    ttk.Label(src, text="Output pattern", style="Card.TLabel").grid(
        row=3, column=0, sticky="w", padx=8, pady=4)
    ttk.Entry(src, textvariable=output_pattern_var).grid(
        row=3, column=1, columnspan=2, sticky="ew", padx=4, pady=4)

    ttk.Label(src, text="Input (optional)", style="Card.TLabel").grid(
        row=4, column=0, sticky="w", padx=8, pady=4)
    input_entry = ttk.Entry(src, textvariable=input_path_var)
    input_entry.grid(row=4, column=1, sticky="ew", padx=4, pady=4)
    if has_dnd and dnd_files:
        input_entry.drop_target_register(dnd_files)
        input_entry.dnd_bind("<<Drop>>", lambda e: handle_drop(e, input_path_var))
    ttk.Button(src, text="Browse…", command=_browse_input).grid(
        row=4, column=2, padx=8, pady=4)

    opts = _card("Options")
    ttk.Label(opts, text="Format", style="Card.TLabel").grid(
        row=0, column=0, sticky="w", padx=8, pady=4)
    ttk.Combobox(opts, textvariable=format_var, state="readonly",
                 values=["zip", "pptx", "docx", "xlsx"], width=8).grid(
        row=0, column=1, sticky="w", padx=4, pady=4)
    ttk.Label(opts, text="Algorithm", style="Card.TLabel").grid(
        row=0, column=1, sticky="e", padx=(0, 8), pady=4)
    ttk.Combobox(opts, textvariable=algo_var, state="readonly",
                 values=ALGOS, width=8).grid(row=0, column=2,
                                             sticky="w", padx=4, pady=4)
    ttk.Label(opts, text="Password", style="Card.TLabel").grid(
        row=1, column=0, sticky="w", padx=8, pady=(4, 8))
    ttk.Entry(opts, textvariable=password_var, show="*", width=24).grid(
        row=1, column=1, columnspan=2, sticky="w", padx=4, pady=(4, 8))

    action = ttk.Frame(tab)
    action.pack(fill="x", pady=(2, 6))
    widgets["run_btn"] = ttk.Button(action, text="Run batch",
                                    style="Accent.TButton", command=_start)
    widgets["run_btn"].pack(side="left")
    widgets["progress"] = ttk.Progressbar(action, mode="determinate")
    widgets["progress"].pack(side="left", padx=12, fill="x", expand=True)

    widgets["log"] = tk.Text(tab, height=8, state="disabled", wrap="word")
    widgets["log"].pack(fill="both", expand=True, pady=(0, 2))

    _sync_mode()
    return tab

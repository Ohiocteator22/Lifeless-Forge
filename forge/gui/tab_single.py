# forge/gui/tab_single.py
"""Create tab – generate pattern archives or compress files/folders."""
import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from forge.core import generate_zip, CompressionOptions
from forge.utils import format_size, format_time
from forge.smart_suggest import suggest_algorithm
from forge.gui.helpers import post, log_to, handle_drop

ALGOS = [
    ("deflate", "DEFLATE (ZIP) – compatible, passwords supported"),
    ("lzma",    "LZMA (XZ) – best ratio, slower"),
    ("zstd",    "Zstandard – great balance"),
    ("lz4",     "LZ4 – fastest"),
    ("brotli",  "Brotli – best for text"),
]
OFFICE_ONLY_DEFLATE = ("pptx", "docx", "xlsx")


def build_tab_single(parent, root, has_dnd, dnd_files):
    tab = ttk.Frame(parent)
    parent.add(tab, text="Create")

    # ------------------------------------------------------------------ vars
    mode_var = tk.StringVar(value="pattern")          # pattern | input
    input_path_var = tk.StringVar()
    size_var = tk.IntVar(value=60)
    pattern_var = tk.StringVar(value="A")
    output_var = tk.StringVar(value="compression_demo.zip")
    format_var = tk.StringVar(value="zip")
    algo_var = tk.StringVar(value="deflate")
    password_var = tk.StringVar()
    show_pwd_var = tk.BooleanVar(value=False)
    legacy_var = tk.BooleanVar(value=False)
    store_var = tk.BooleanVar(value=False)

    widgets = {}

    # ---------------------------------------------------------------- actions
    def _browse_input():
        chosen = filedialog.askdirectory() if mode_var.get() == "input" and \
            os.path.isdir(input_path_var.get()) else filedialog.askopenfilename()
        if chosen:
            input_path_var.set(chosen)
            mode_var.set("input")
            _sync_mode()

    def _sync_mode():
        is_input = mode_var.get() == "input"
        widgets["input_entry"].configure(state="normal" if is_input else "disabled")
        widgets["size_spin"].configure(state="disabled" if is_input else "normal")
        widgets["pattern_entry"].configure(state="disabled" if is_input else "normal")

    def _recommend():
        path = input_path_var.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showinfo("Recommend", "Set a valid input path first "
                                             "(or use pattern mode).")
            return
        try:
            result = suggest_algorithm(path)
        except Exception as e:
            messagebox.showerror("Recommend", str(e))
            return
        algo_var.set(result["algorithm"])
        widgets["algo_tip"].configure(text=result["reason"])
        log_to(widgets["log"], f"💡 Suggested {result['algorithm'].upper()}: "
                               f"{result['reason']}")

    def _set_busy(busy: bool):
        post(root, lambda: widgets["generate_btn"].configure(
            state="disabled" if busy else "normal"))
        if busy:
            post(root, lambda: widgets["progress"].configure(value=0))

    def _start():
        _sync_mode()
        use_input = mode_var.get() == "input" and input_path_var.get().strip()
        source = None
        size_mb = None
        if use_input:
            source = input_path_var.get().strip()
            if not os.path.exists(source):
                messagebox.showerror("Create", f"Input not found:\n{source}")
                return
        else:
            size_mb = size_var.get()
            if size_mb is None or size_mb <= 0:
                messagebox.showerror("Create", "Size must be a positive number of MB.")
                return

        fmt = format_var.get()
        algo = algo_var.get()
        password = password_var.get() or None
        if password and fmt in OFFICE_ONLY_DEFLATE:
            messagebox.showerror("Create", "Encryption is only supported for ZIP.")
            return

        def work():
            _set_busy(True)
            log_to_later(f"▶ Creating {output_var.get()} …")
            try:
                opts = CompressionOptions(
                    output=output_var.get(),
                    extracted_mb=size_mb,
                    pattern=pattern_var.get() or "A",
                    compression=not store_var.get(),
                    password=password,
                    progress_callback=lambda cur, total: post(
                        root, lambda: widgets["progress"].configure(
                            value=(cur / total * 100) if total else 0)),
                    legacy_crypto=legacy_var.get(),
                    fmt=fmt,
                    algo=algo,
                    source=source,
                )
                stats = generate_zip(opts)
                log_to_later(f"✔ Created: {stats['output']} "
                             f"({stats['format'].upper()} / {stats['algo'].upper()})")
                log_to_later(f"   {format_size(stats['extracted_bytes'])} → "
                             f"{format_size(stats['compressed_bytes'])} "
                             f"(ratio {stats['ratio']:.2f}×, "
                             f"{format_time(stats.get('time', 0))})")
                if password:
                    log_to_later("   Note: " + ("legacy ZipCrypto used."
                                                if legacy_var.get()
                                                else "AES-256 encryption used."))
            except Exception as e:
                log_to_later(f"✖ Error: {e}")
                post(root, lambda: messagebox.showerror("Generation error", str(e)))
            finally:
                _set_busy(False)
                post(root, lambda: widgets["progress"].configure(value=0))

        threading.Thread(target=work, daemon=True).start()

    def log_to_later(msg):
        post(root, lambda: log_to(widgets["log"], msg))

    # ------------------------------------------------------------------ layout
    def _card(title):
        card = ttk.Labelframe(tab, text=title, style="Card.TLabelframe")
        card.pack(fill="x", padx=2, pady=(0, 8))
        card.columnconfigure(1, weight=1)
        return card

    # --- source
    src = _card("Source")
    mode_row = ttk.Frame(src, style="Card.TFrame")
    mode_row.grid(row=0, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 2))
    ttk.Radiobutton(mode_row, text="Generate test data from pattern",
                    variable=mode_var, value="pattern",
                    style="Card.TRadiobutton", command=_sync_mode
                    ).pack(side="left", padx=(0, 16))
    ttk.Radiobutton(mode_row, text="Compress an existing file or folder",
                    variable=mode_var, value="input",
                    style="Card.TRadiobutton", command=_sync_mode
                    ).pack(side="left")

    ttk.Label(src, text="Input path", style="Card.TLabel").grid(
        row=1, column=0, sticky="w", padx=8, pady=4)
    widgets["input_entry"] = ttk.Entry(src, textvariable=input_path_var)
    widgets["input_entry"].grid(row=1, column=1, sticky="ew", padx=4, pady=4)
    ttk.Button(src, text="Browse…", command=_browse_input).grid(
        row=1, column=2, padx=8, pady=4)
    if has_dnd and dnd_files:
        widgets["input_entry"].drop_target_register(dnd_files)
        widgets["input_entry"].dnd_bind(
            "<<Drop>>", lambda e: (handle_drop(e, input_path_var),
                                   mode_var.set("input"), _sync_mode()))

    ttk.Label(src, text="Size (MB)", style="Card.TLabel").grid(
        row=2, column=0, sticky="w", padx=8, pady=4)
    size_row = ttk.Frame(src, style="Card.TFrame")
    size_row.grid(row=2, column=1, sticky="ew", padx=4, pady=4)
    widgets["size_spin"] = ttk.Spinbox(size_row, from_=1, to=102400,
                                       textvariable=size_var, width=10)
    widgets["size_spin"].pack(side="left")
    ttk.Label(size_row, text="Pattern", style="Card.TLabel").pack(
        side="left", padx=(28, 6))
    widgets["pattern_entry"] = ttk.Entry(size_row, textvariable=pattern_var, width=12)
    widgets["pattern_entry"].pack(side="left")

    # --- output
    out = _card("Output")
    ttk.Label(out, text="File name", style="Card.TLabel").grid(
        row=0, column=0, sticky="w", padx=8, pady=4)
    ttk.Entry(out, textvariable=output_var).grid(
        row=0, column=1, columnspan=2, sticky="ew", padx=4, pady=4)

    ttk.Label(out, text="Format", style="Card.TLabel").grid(
        row=1, column=0, sticky="w", padx=8, pady=4)
    ttk.Combobox(out, textvariable=format_var, state="readonly",
                 values=["zip", "pptx", "docx", "xlsx"], width=8).grid(
        row=1, column=1, sticky="w", padx=4, pady=4)
    ttk.Label(out, text="(Office formats use DEFLATE)", style="Card.TLabel").grid(
        row=1, column=1, sticky="w", padx=(90, 0), pady=4)

    ttk.Label(out, text="Algorithm", style="Card.TLabel").grid(
        row=2, column=0, sticky="w", padx=8, pady=4)
    algo_box = ttk.Combobox(out, textvariable=algo_var, state="readonly",
                            values=[a for a, _ in ALGOS], width=10)
    algo_box.grid(row=2, column=1, sticky="w", padx=4, pady=4)
    widgets["algo_tip"] = ttk.Label(out, text=ALGOS[0][1], style="Card.TLabel")
    widgets["algo_tip"].grid(row=2, column=1, sticky="w", padx=(90, 0), pady=4)
    algo_box.bind("<<ComboboxSelected>>",
                  lambda e: widgets["algo_tip"].configure(
                      text=dict(ALGOS)[algo_var.get()]))
    ttk.Button(out, text="✨ Recommend", command=_recommend).grid(
        row=2, column=2, padx=8, pady=4)

    # --- security
    sec = _card("Security & options")
    ttk.Label(sec, text="Password", style="Card.TLabel").grid(
        row=0, column=0, sticky="w", padx=8, pady=4)
    pwd_entry = ttk.Entry(sec, textvariable=password_var, show="*", width=24)
    pwd_entry.grid(row=0, column=1, sticky="w", padx=4, pady=4)
    ttk.Checkbutton(sec, text="Show", variable=show_pwd_var,
                    style="Card.TCheckbutton",
                    command=lambda: pwd_entry.configure(
                        show="" if show_pwd_var.get() else "*")).grid(
        row=0, column=1, sticky="e", padx=8)
    ttk.Checkbutton(sec, text="Legacy ZipCrypto instead of AES-256 "
                              "(weak, Windows-native)",
                    variable=legacy_var, style="Card.TCheckbutton").grid(
        row=1, column=0, columnspan=3, sticky="w", padx=8, pady=2)
    ttk.Checkbutton(sec, text="Store without compression (ZIP only)",
                    variable=store_var, style="Card.TCheckbutton").grid(
        row=2, column=0, columnspan=3, sticky="w", padx=8, pady=(2, 8))

    # --- action row
    action = ttk.Frame(tab)
    action.pack(fill="x", pady=(2, 6))
    widgets["generate_btn"] = ttk.Button(action, text="Create archive",
                                         style="Accent.TButton", command=_start)
    widgets["generate_btn"].pack(side="left")
    widgets["progress"] = ttk.Progressbar(action, mode="determinate")
    widgets["progress"].pack(side="left", padx=12, fill="x", expand=True)

    widgets["log"] = tk.Text(tab, height=8, state="disabled", wrap="word")
    widgets["log"].pack(fill="both", expand=True, pady=(0, 2))

    _sync_mode()
    return tab

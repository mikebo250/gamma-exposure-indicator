"""
Gamma Exposure Indicator — GUI
Run: python gui.py
"""

import ctypes
import json
import logging
import os
import queue
import sys
import tempfile
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, scrolledtext, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── HiDPI / 4K: tell Windows we handle scaling ourselves ─────────────────────
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

# ── Color palette ─────────────────────────────────────────────────────────────
BG       = "#0f172a"   # deepest background
PANEL    = "#1e293b"   # sidebar / panel surface
CARD     = "#263248"   # metric cards
CARD2    = "#2d3c52"   # lighter card variant
BORDER   = "#3b4f68"   # subtle dividers
TEXT     = "#e2e8f0"   # primary text
DIM      = "#94a3b8"   # secondary / label text
BLUE     = "#3b82f6"
BLUE_HV  = "#60a5fa"
GREEN    = "#22c55e"
RED      = "#f87171"
AMBER    = "#fbbf24"
TEAL     = "#2dd4bf"

# ── Persistent presets ────────────────────────────────────────────────────────
_PRESETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gex_presets.json")
_DEFAULT_PRESETS = [
    "AAPL", "MSFT", "TSLA", "NVDA", "SPX",
    "META", "GOOG", "AMZN", "NFLX", "DIS",
    "JPM",  "INTC", "AMD",  "CRM",  "ARM",
]

def _load_presets() -> list:
    try:
        with open(_PRESETS_PATH) as f:
            data = json.load(f)
            return data if isinstance(data, list) else list(_DEFAULT_PRESETS)
    except Exception:
        return list(_DEFAULT_PRESETS)

def _save_presets(presets: list) -> None:
    try:
        with open(_PRESETS_PATH, "w") as f:
            json.dump(presets, f, indent=2)
    except Exception:
        pass


# ── Thread-safe logging ───────────────────────────────────────────────────────
class _QueueHandler(logging.Handler):
    def __init__(self, q: queue.Queue):
        super().__init__()
        self.q = q

    def emit(self, record):
        self.q.put(self.format(record))



# ── Main Application ──────────────────────────────────────────────────────────
class GEXApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Gamma Exposure Indicator")
        self.root.configure(bg=BG)
        self.root.state("zoomed")           # start maximised (Windows)
        self.root.minsize(1200, 760)

        self.log_queue: queue.Queue = queue.Queue()
        self.is_running   = False
        self.results: list = []             # [{ticker, data}, ...]
        self.result_idx   = 0
        self.presets: list = _load_presets()
        self._current_chart_json: str = ""
        self._current_chart_html: str = ""

        # Metric value labels — populated in _build_metrics_section
        self.metric_vals: dict = {}

        self._build_ui()
        self._setup_logging()
        self._poll_log()

    # ── Logging ───────────────────────────────────────────────────────────────
    def _setup_logging(self):
        lg = logging.getLogger()
        lg.setLevel(logging.INFO)
        h = _QueueHandler(self.log_queue)
        h.setFormatter(logging.Formatter(
            "%(asctime)s  %(levelname)-8s  %(message)s", "%H:%M:%S"
        ))
        lg.addHandler(h)

    def _poll_log(self):
        while True:
            try:
                msg = self.log_queue.get_nowait()
                self.log_text.configure(state="normal")
                self.log_text.insert(tk.END, msg + "\n")
                self.log_text.see(tk.END)
                self.log_text.configure(state="disabled")
            except queue.Empty:
                break
        self.root.after(100, self._poll_log)

    # ── Top-level layout ──────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=8, pady=(6, 0))

        # Resizable horizontal pane — drag the sash between sidebar and chart
        paned = tk.PanedWindow(
            body, orient=tk.HORIZONTAL,
            bg=BORDER, sashwidth=5, sashrelief=tk.FLAT, handlesize=0,
        )
        paned.pack(fill=tk.BOTH, expand=True)

        sidebar_outer = tk.Frame(paned, bg=PANEL)
        paned.add(sidebar_outer, width=380, minsize=240, stretch="never")
        self._build_sidebar(sidebar_outer)

        right = tk.Frame(paned, bg=BG)
        paned.add(right, minsize=400, stretch="always")
        self._build_chart_panel(right)
        self._build_log_panel(right)

        self._build_statusbar()

    # ── Header ────────────────────────────────────────────────────────────────
    def _build_header(self):
        hdr = tk.Frame(self.root, bg=PANEL, height=64)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)

        # Left title block
        title_block = tk.Frame(hdr, bg=PANEL)
        title_block.pack(side=tk.LEFT, padx=24, pady=10)
        tk.Label(
            title_block, text="Gamma Exposure Indicator",
            font=("Segoe UI Semibold", 18), fg=TEXT, bg=PANEL,
        ).pack(anchor="w")
        tk.Label(
            title_block, text="Options GEX Analysis  •  CBOE Real-Time Data",
            font=("Segoe UI", 9), fg=DIM, bg=PANEL,
        ).pack(anchor="w")

        # Right separator line at bottom of header
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill=tk.X)

    # ── Scrollable sidebar ────────────────────────────────────────────────────
    def _build_sidebar(self, outer: tk.Frame):
        cvs = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
        sb  = ttk.Scrollbar(outer, orient="vertical", command=cvs.yview)
        cvs.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        cvs.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        inner = tk.Frame(cvs, bg=PANEL)
        win_id = cvs.create_window((0, 0), window=inner, anchor="nw")

        def _resize_inner(e):
            cvs.itemconfig(win_id, width=e.width)
        cvs.bind("<Configure>", _resize_inner)

        inner.bind("<Configure>", lambda _: cvs.configure(scrollregion=cvs.bbox("all")))

        def _wheel(e):
            cvs.yview_scroll(int(-1 * (e.delta / 120)), "units")
        cvs.bind("<MouseWheel>", _wheel)
        inner.bind("<MouseWheel>", _wheel)

        self._build_queue_section(inner)
        self._build_options_section(inner)
        self._build_run_button(inner)
        self._build_metrics_section(inner)

    # ── Queue section ─────────────────────────────────────────────────────────
    def _build_queue_section(self, parent):
        self._sec(parent, "TICKER QUEUE")
        self._delete_mode = False

        # ── Quick Add header ──────────────────────────────────────────────────
        qa_header = tk.Frame(parent, bg=PANEL)
        qa_header.pack(fill=tk.X, padx=16, pady=(0, 4))
        tk.Label(qa_header, text="Quick Add", font=("Segoe UI", 9),
                 fg=DIM, bg=PANEL).pack(side=tk.LEFT)

        self._delete_btn = tk.Button(
            qa_header, text="Delete",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            activebackground=CARD, activeforeground=RED,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=self._toggle_delete_mode,
        )
        self._delete_btn.pack(side=tk.RIGHT, padx=(4, 0))

        tk.Button(
            qa_header, text="+ Add",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            activebackground=CARD, activeforeground=GREEN,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=self._show_add_entry,
        ).pack(side=tk.RIGHT)

        # ── Inline add entry (hidden until + Add is clicked) ─────────────────
        self._add_entry_frame = tk.Frame(parent, bg=PANEL)
        self._add_entry_var = tk.StringVar()
        self._add_entry_widget = tk.Entry(
            self._add_entry_frame,
            textvariable=self._add_entry_var,
            font=("Segoe UI Semibold", 11),
            fg=TEXT, bg=CARD, insertbackground=TEXT,
            relief=tk.FLAT, bd=8,
        )
        self._add_entry_widget.pack(fill=tk.X, padx=16, pady=(0, 6))
        self._add_entry_widget.bind("<Return>", lambda _: self._confirm_add_entry())
        self._add_entry_widget.bind("<Escape>", lambda _: self._hide_add_entry())

        # ── Chips frame ───────────────────────────────────────────────────────
        self.chips_frame = tk.Frame(parent, bg=PANEL)
        self.chips_frame.pack(fill=tk.X, padx=16, pady=(0, 10))
        self._rebuild_chips()

        # ── Queue list ────────────────────────────────────────────────────────
        lbl_row = tk.Frame(parent, bg=PANEL)
        lbl_row.pack(fill=tk.X, padx=16, pady=(0, 4))
        tk.Label(lbl_row, text="Queue", font=("Segoe UI", 9),
                 fg=DIM, bg=PANEL).pack(side=tk.LEFT)
        tk.Button(
            lbl_row, text="Clear All",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            activebackground=CARD, activeforeground=RED,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=lambda: self.lb.delete(0, tk.END),
        ).pack(side=tk.RIGHT)

        lb_frame = tk.Frame(parent, bg=CARD, padx=1, pady=1)
        lb_frame.pack(fill=tk.X, padx=16, pady=(0, 4))

        self.lb = tk.Listbox(
            lb_frame,
            font=("Segoe UI Semibold", 11),
            fg=TEXT, bg=CARD,
            selectbackground=BLUE, selectforeground="#fff",
            relief=tk.FLAT, bd=0, height=5, activestyle="none",
        )
        self.lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ttk.Scrollbar(lb_frame, orient="vertical",
                      command=self.lb.yview).pack(side=tk.RIGHT, fill=tk.Y)

        tk.Button(
            parent, text="Remove Selected",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            activebackground=CARD, activeforeground=RED,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=lambda: [self.lb.delete(i) for i in reversed(self.lb.curselection())],
        ).pack(anchor="e", padx=16, pady=(0, 4))

    # ── Rebuild chip buttons ──────────────────────────────────────────────────
    def _rebuild_chips(self):
        for w in self.chips_frame.winfo_children():
            w.destroy()

        CHIPS_PER_ROW = 4
        rows = [
            self.presets[i: i + CHIPS_PER_ROW]
            for i in range(0, len(self.presets), CHIPS_PER_ROW)
        ]
        for row_tickers in rows:
            row = tk.Frame(self.chips_frame, bg=PANEL)
            row.pack(fill=tk.X, pady=(0, 4))
            for t in row_tickers:
                chip = tk.Frame(row, bg=CARD2, cursor="hand2")
                chip.pack(side=tk.LEFT, padx=(0, 5))

                lbl = tk.Label(
                    chip, text=t,
                    font=("Segoe UI", 9, "bold"),
                    fg=TEXT, bg=CARD2, padx=9, pady=5, cursor="hand2",
                )
                lbl.pack(side=tk.LEFT)
                lbl.bind("<Button-1>", lambda _, x=t: self._add_ticker(x))
                chip.bind("<Button-1>", lambda _, x=t: self._add_ticker(x))

                if self._delete_mode:
                    x_lbl = tk.Label(
                        chip, text="✕",
                        font=("Segoe UI", 8, "bold"),
                        fg=RED, bg=CARD2, padx=4, pady=5, cursor="hand2",
                    )
                    x_lbl.pack(side=tk.LEFT)
                    x_lbl.bind("<Button-1>", lambda _, ticker=t: self._remove_preset(ticker))

    # ── Quick-add inline entry helpers ────────────────────────────────────────
    def _show_add_entry(self):
        self._add_entry_frame.pack(fill=tk.X, before=self.chips_frame)
        self._add_entry_var.set("")
        self._add_entry_widget.focus_set()

    def _hide_add_entry(self):
        self._add_entry_frame.pack_forget()

    def _confirm_add_entry(self):
        ticker = self._add_entry_var.get().strip().upper()
        if ticker and ticker not in self.presets:
            self.presets.append(ticker)
            _save_presets(self.presets)
            self._rebuild_chips()
        self._hide_add_entry()

    def _toggle_delete_mode(self):
        self._delete_mode = not self._delete_mode
        if self._delete_mode:
            self._delete_btn.configure(fg=RED, bg=CARD)
        else:
            self._delete_btn.configure(fg=DIM, bg=PANEL)
        self._rebuild_chips()

    def _remove_preset(self, ticker: str):
        if ticker in self.presets:
            self.presets.remove(ticker)
            _save_presets(self.presets)
            self._rebuild_chips()

    # ── Options section ───────────────────────────────────────────────────────
    def _build_options_section(self, parent):
        self._sec(parent, "OPTIONS")

        self.flip_var  = tk.BooleanVar(value=True)
        self.dte_var   = tk.BooleanVar(value=False)
        self.split_var = tk.BooleanVar(value=False)

        self._cb(parent, "Calculate Flip Point",       self.flip_var)
        self._cb(parent, "Zero DTE Only  (0DTE)",      self.dte_var)
        self._cb(parent, "Split Visualization  (Calls / Puts)", self.split_var)

        exp = tk.Frame(parent, bg=PANEL)
        exp.pack(fill=tk.X, padx=16, pady=(10, 8))
        tk.Label(exp, text="Expiration Type", font=("Segoe UI", 9),
                 fg=DIM, bg=PANEL).pack(anchor="w")

        self.exp_var = tk.StringVar(value="all")
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("D.TCombobox",
                    fieldbackground=CARD, background=CARD,
                    foreground=TEXT, selectbackground=BLUE,
                    arrowcolor=DIM)
        ttk.Combobox(
            exp, textvariable=self.exp_var,
            values=["all", "standard", "weekly", "monthly", "quarterly"],
            state="readonly", font=("Segoe UI", 10), style="D.TCombobox",
        ).pack(fill=tk.X, pady=(4, 0))

    # ── Run button ────────────────────────────────────────────────────────────
    def _build_run_button(self, parent):
        f = tk.Frame(parent, bg=PANEL)
        f.pack(fill=tk.X, padx=16, pady=16)
        self.run_btn = tk.Button(
            f, text="Run Analysis",
            font=("Segoe UI Semibold", 13),
            fg="#fff", bg=BLUE,
            activebackground=BLUE_HV, activeforeground="#fff",
            relief=tk.FLAT, bd=0, pady=13, cursor="hand2",
            command=self._start,
        )
        self.run_btn.pack(fill=tk.X)

    # ── Key metrics section ───────────────────────────────────────────────────
    def _build_metrics_section(self, parent):
        self._sec(parent, "KEY METRICS")

        f = tk.Frame(parent, bg=PANEL)
        f.pack(fill=tk.X, padx=16, pady=(0, 20))

        # Three primary metric cards
        for label, key, color in [
            ("CALL WALL",  "call_wall_strike", BLUE),
            ("PUT WALL",   "put_wall_strike",  RED),
            ("FLIP POINT", "flip_point",       AMBER),
        ]:
            card = tk.Frame(f, bg=CARD)
            card.pack(fill=tk.X, pady=(0, 5))

            tk.Frame(card, bg=color, width=4).pack(side=tk.LEFT, fill=tk.Y)

            inner = tk.Frame(card, bg=CARD)
            inner.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=8)

            tk.Label(inner, text=label, font=("Segoe UI", 7, "bold"),
                     fg=DIM, bg=CARD).pack(anchor="w")

            val = tk.Label(inner, text="—",
                           font=("Segoe UI Semibold", 16),
                           fg=color, bg=CARD)
            val.pack(anchor="w")
            self.metric_vals[key] = val

        # Divider
        tk.Frame(f, bg=BORDER, height=1).pack(fill=tk.X, pady=(4, 8))

        # Top calls / top puts — compact two-column grid
        for label, key, color in [
            ("TOP CALLS", "top_calls", BLUE),
            ("TOP PUTS",  "top_puts",  RED),
        ]:
            row = tk.Frame(f, bg=CARD)
            row.pack(fill=tk.X, pady=(0, 4))

            tk.Frame(row, bg=color, width=4).pack(side=tk.LEFT, fill=tk.Y)

            inner = tk.Frame(row, bg=CARD)
            inner.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=12, pady=6)

            tk.Label(inner, text=label, font=("Segoe UI", 7, "bold"),
                     fg=DIM, bg=CARD).pack(anchor="w")
            val = tk.Label(inner, text="—",
                           font=("Consolas", 11),
                           fg=TEXT, bg=CARD)
            val.pack(anchor="w")
            self.metric_vals[key] = val

    def _update_metrics(self, data: dict):
        for key, lbl in self.metric_vals.items():
            raw = data.get(key)
            lbl.configure(text=str(raw) if raw not in (None, "", "N/A") else "—")

    def _clear_metrics(self):
        for lbl in self.metric_vals.values():
            lbl.configure(text="—")

    # ── Chart panel ───────────────────────────────────────────────────────────
    def _build_chart_panel(self, parent):
        self.chart_frame = tk.Frame(parent, bg=PANEL)
        self.chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 6))

        # Top bar: section label + nav + actions
        top = tk.Frame(self.chart_frame, bg=PANEL)
        top.pack(fill=tk.X, padx=12, pady=(10, 6))

        tk.Label(top, text="GEX CHART",
                 font=("Segoe UI", 8, "bold"), fg=DIM, bg=PANEL).pack(side=tk.LEFT)

        # Action buttons (right side)
        self.open_browser_btn = tk.Button(
            top, text="Open in Browser",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            activebackground=CARD, activeforeground=TEXT,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=self._open_in_browser,
            state=tk.DISABLED,
        )
        self.open_browser_btn.pack(side=tk.RIGHT, padx=(6, 0))

        # Nav: prev / label / next
        self.nav_frame = tk.Frame(top, bg=PANEL)
        self.nav_frame.pack(side=tk.RIGHT, padx=(0, 16))

        self.prev_btn = self._nav_btn(self.nav_frame, "◀", self._prev)
        self.prev_btn.pack(side=tk.LEFT)

        self.nav_lbl = tk.Label(
            self.nav_frame, text="",
            font=("Segoe UI Semibold", 10), fg=TEXT, bg=PANEL,
            width=16,
        )
        self.nav_lbl.pack(side=tk.LEFT, padx=8)

        self.next_btn = self._nav_btn(self.nav_frame, "▶", self._next)
        self.next_btn.pack(side=tk.LEFT)

        self.nav_frame.pack_forget()

        tk.Frame(self.chart_frame, bg=BORDER, height=1).pack(fill=tk.X, padx=12)

        # Chart display area
        self.chart_canvas = tk.Canvas(
            self.chart_frame, bg=PANEL, highlightthickness=0,
        )
        self.chart_canvas.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        # Placeholder text
        self._chart_placeholder()

    def _chart_placeholder(self):
        self.chart_canvas.delete("all")
        self.chart_canvas.update_idletasks()
        cx = self.chart_canvas.winfo_width()  // 2 or 400
        cy = self.chart_canvas.winfo_height() // 2 or 250
        self.chart_canvas.create_text(
            cx, cy,
            text="Add tickers to the queue and click  Run Analysis",
            font=("Segoe UI", 12), fill=DIM,
        )

    # ── Log panel ─────────────────────────────────────────────────────────────
    def _build_log_panel(self, parent):
        frame = tk.Frame(parent, bg=PANEL, height=180)
        frame.pack(fill=tk.X)
        frame.pack_propagate(False)

        top = tk.Frame(frame, bg=PANEL)
        top.pack(fill=tk.X, padx=12, pady=(10, 4))
        tk.Label(top, text="LOG", font=("Segoe UI", 8, "bold"),
                 fg=DIM, bg=PANEL).pack(side=tk.LEFT)
        tk.Button(
            top, text="Clear",
            font=("Segoe UI", 8), fg=DIM, bg=PANEL,
            relief=tk.FLAT, bd=0, cursor="hand2",
            command=self._clear_log,
        ).pack(side=tk.RIGHT)

        tk.Frame(frame, bg=BORDER, height=1).pack(fill=tk.X, padx=12)

        self.log_text = scrolledtext.ScrolledText(
            frame,
            font=("Consolas", 8),
            fg="#adbac7", bg="#0d1117",
            insertbackground="#adbac7",
            state="disabled", relief=tk.FLAT, bd=0,
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 8))

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.configure(state="disabled")

    # ── Status bar ────────────────────────────────────────────────────────────
    def _build_statusbar(self):
        self.status_var = tk.StringVar(value="Ready — add tickers and click Run Analysis")
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill=tk.X)
        tk.Label(
            self.root, textvariable=self.status_var,
            font=("Segoe UI", 9), fg=DIM, bg=PANEL,
            anchor="w", padx=14, pady=5,
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # ── Widget helpers ────────────────────────────────────────────────────────
    def _sec(self, parent, text: str):
        tk.Label(parent, text=text, font=("Segoe UI", 8, "bold"),
                 fg=DIM, bg=PANEL).pack(padx=16, pady=(16, 4), anchor="w")
        tk.Frame(parent, bg=BORDER, height=1).pack(fill=tk.X, padx=16, pady=(0, 10))

    def _cb(self, parent, text: str, var: tk.BooleanVar):
        tk.Checkbutton(
            parent, text=text, variable=var,
            font=("Segoe UI", 10), fg=TEXT, bg=PANEL,
            activebackground=PANEL, activeforeground=TEXT,
            selectcolor=CARD, relief=tk.FLAT, bd=0,
        ).pack(padx=16, pady=3, anchor="w")

    def _btn(self, parent, text: str, color: str, cmd,
             pad_x: int = 10, pad_y: int = 6, font_size: int = 9) -> tk.Button:
        return tk.Button(
            parent, text=text,
            font=("Segoe UI", font_size, "bold"),
            fg="#fff", bg=color,
            activebackground=color, activeforeground="#fff",
            relief=tk.FLAT, bd=0, padx=pad_x, pady=pad_y,
            cursor="hand2", command=cmd,
        )

    def _nav_btn(self, parent, text: str, cmd) -> tk.Button:
        return tk.Button(
            parent, text=text,
            font=("Segoe UI", 10, "bold"),
            fg=TEXT, bg=CARD2,
            activebackground=BLUE, activeforeground="#fff",
            relief=tk.FLAT, bd=0, padx=10, pady=4,
            cursor="hand2", command=cmd,
        )

    # ── Ticker queue helpers ──────────────────────────────────────────────────
    def _add_ticker(self, ticker: str):
        ticker = ticker.strip().upper()
        if ticker and ticker not in self.lb.get(0, tk.END):
            self.lb.insert(tk.END, ticker)

    def _add_from_entry(self):
        raw = self.entry_var.get()
        for t in raw.replace(",", " ").split():
            self._add_ticker(t.upper())
        self.entry_var.set("")

    # ── Analysis ──────────────────────────────────────────────────────────────
    def _start(self):
        if self.is_running:
            return
        tickers = list(self.lb.get(0, tk.END))
        if not tickers:
            messagebox.showwarning("Queue Empty",
                                   "Add at least one ticker to the queue.")
            return

        self.is_running = True
        self.results.clear()
        self.result_idx = 0
        self._clear_metrics()
        self._clear_log()
        self._chart_placeholder()
        self.nav_frame.pack_forget()
        self.open_orig_btn.configure(state=tk.DISABLED)
        self.open_viewer_btn.configure(state=tk.DISABLED)

        self.run_btn.configure(text="Running...", bg=CARD, state=tk.DISABLED)
        self.status_var.set(
            f"Processing {len(tickers)} ticker(s):  {',  '.join(tickers)}"
        )
        threading.Thread(target=self._run_all, args=(tickers,), daemon=True).start()

    def _run_all(self, tickers: list):
        from src.app_manager import GEXIndicatorManager

        for i, ticker in enumerate(tickers):
            self.root.after(
                0, self.status_var.set,
                f"[{i + 1} / {len(tickers)}]  Downloading {ticker} ..."
            )
            try:
                manager = GEXIndicatorManager(
                    urls=[f"https://www.cboe.com/delayed_quotes/{ticker.lower()}/quote_table"],
                    expiration_type=self.exp_var.get(),
                    expiration_month="all",
                    split_visualization=self.split_var.get(),
                    parse_only_zero_dte=self.dte_var.get(),
                    calc_flip_point=self.flip_var.get(),
                )
                metrics = manager.run(headless=True, telegram_chat_id="gui")
                asset_key = next(iter(metrics)) if metrics else None
                data = metrics[asset_key] if asset_key else {"error": "No data"}
                self.root.after(0, self._append_result, ticker, data)
            except Exception as exc:
                self.root.after(0, self._append_result, ticker, {"error": str(exc)})

        self.root.after(0, self._all_done)

    def _append_result(self, ticker: str, data: dict):
        self.results.append({"ticker": ticker, "data": data})
        self.nav_frame.pack(side=tk.RIGHT, padx=(0, 16))
        self._show(len(self.results) - 1)

    def _all_done(self):
        self._reset_btn()
        errors = [r for r in self.results if "error" in r["data"]]
        ok = len(self.results) - len(errors)
        self.status_var.set(
            f"Complete — {ok}/{len(self.results)} succeeded"
            + (f",  {len(errors)} failed" if errors else "")
        )
        if errors:
            messagebox.showwarning(
                "Errors",
                "The following tickers failed:\n"
                + "\n".join(f"  {e['ticker']}: {e['data']['error']}" for e in errors),
            )

    def _reset_btn(self):
        self.is_running = False
        self.run_btn.configure(text="Run Analysis", bg=BLUE, state=tk.NORMAL)

    # ── Chart navigation ──────────────────────────────────────────────────────
    def _show(self, idx: int):
        if not self.results:
            return
        idx = max(0, min(idx, len(self.results) - 1))
        self.result_idx = idx
        r = self.results[idx]
        ticker, data = r["ticker"], r["data"]

        total = len(self.results)
        self.nav_lbl.configure(text=f"{ticker}   {idx + 1} / {total}")
        self.prev_btn.configure(state=tk.NORMAL if idx > 0       else tk.DISABLED)
        self.next_btn.configure(state=tk.NORMAL if idx < total-1 else tk.DISABLED)

        if "error" not in data:
            self._update_metrics(data)
            chart_json = data.get("chart_json", "")
            if chart_json:
                self._current_chart_json = chart_json
                self.open_browser_btn.configure(state=tk.NORMAL)
                self._render_chart(chart_json)
            else:
                self._clear_metrics()
                self._chart_placeholder()
        else:
            self._clear_metrics()
            self._chart_error(data["error"])

    def _prev(self):
        self._show(self.result_idx - 1)

    def _next(self):
        self._show(self.result_idx + 1)

    # ── Chart rendering ───────────────────────────────────────────────────────
    def _render_chart(self, chart_json: str):
        """Write the Plotly chart to a temp HTML file and open it in the browser."""
        try:
            import plotly.io as pio
            fig = pio.from_json(chart_json)
            tmp = tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w")
            tmp.close()
            pio.write_html(fig, file=tmp.name, auto_open=False, include_plotlyjs="cdn")
            self._current_chart_html = tmp.name
            webbrowser.open("file://" + os.path.abspath(tmp.name))

            self.chart_canvas.delete("all")
            self.chart_canvas.update_idletasks()
            cx = self.chart_canvas.winfo_width()  // 2 or 400
            cy = self.chart_canvas.winfo_height() // 2 or 250
            self.chart_canvas.create_text(
                cx, cy,
                text="Interactive chart opened in your browser",
                font=("Segoe UI", 12), fill=DIM,
            )
        except Exception as exc:
            self._chart_error(str(exc))

    def _chart_error(self, msg: str):
        self.chart_canvas.delete("all")
        cx = self.chart_canvas.winfo_width()  // 2 or 400
        cy = self.chart_canvas.winfo_height() // 2 or 250
        self.chart_canvas.create_text(
            cx, cy, text=f"Error displaying chart:\n{msg}",
            font=("Segoe UI", 11), fill=RED, justify="center",
        )

    def _open_in_browser(self):
        if self._current_chart_html and os.path.exists(self._current_chart_html):
            webbrowser.open("file://" + os.path.abspath(self._current_chart_html))
        elif self._current_chart_json:
            self._render_chart(self._current_chart_json)


# ── Entry point ───────────────────────────────────────────────────────────────
def main():
    root = tk.Tk()
    GEXApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

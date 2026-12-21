"""Smart Parking Lot Simulator - antarmuka GUI (Tkinter) untuk petugas parkir.

Jalankan dengan:  python gui.py
Logika sistem tetap memakai ParkingService; berkas ini hanya tampilan.
Rutinitas gambar (kendaraan, panah graph, tema) ada di gui_draw.py.
"""

import contextlib
import io
import math
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

import gui_draw as dw
from main import DATA_FILE, format_record, run_demo
from models.data_model import CATEGORIES, rupiah
from services import storage
from services.presenter import (
    departure_time,
    describe_arrival,
    describe_departure,
    describe_find,
    describe_route,
    load_system,
)
from structures.graph import ENTRY_NODE, EXIT_NODE

MONO = "TkFixedFont"
SLOTS_PER_ROW = 5
FLASH_TICKS = 6


class ParkingApp:
    def __init__(self, root, system, data_file=DATA_FILE, note=""):
        self.root = root
        self.system = system
        self.data_file = data_file

        root.title("Smart Parking Lot Simulator")
        root.geometry("1280x780")
        root.minsize(1100, 680)
        root.configure(bg=dw.BG)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.plate_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.hours_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.start_var = tk.StringVar(value=ENTRY_NODE)
        self.end_var = tk.StringVar(value=EXIT_NODE)
        self.filter_var = tk.StringVar()
        self.next_slot_var = tk.StringVar()
        self.clock_var = tk.StringVar()

        # Keadaan animasi / sorotan
        self._flash_ids = set()
        self._flash_on = False
        self._flash_job = None
        self._hover_slot = None
        self._anim_job = None
        self._clock_job = None
        self.graph_state = self._empty_graph_state()

        self._setup_style()
        self._build_header()
        self._build_cards()
        self._build_body()
        self._build_statusbar()
        self._bind_keys()

        self.plate_var.trace_add("write", self._on_plate_change)
        self.category_var.trace_add("write", lambda *_: self._update_next_slot())
        self.filter_var.trace_add("write", lambda *_: self._refresh_history())

        if note:
            self.log(note, "info")

        self.refresh()
        self._tick_clock()

    # ==================================================
    # GAYA
    # ==================================================

    def _setup_style(self):
        style = ttk.Style(self.root)

        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", font=(dw.FONT, 10), background=dw.BG)
        style.configure("TFrame", background=dw.BG)
        style.configure("Card.TFrame", background=dw.CARD)
        style.configure("TLabel", background=dw.BG, foreground=dw.INK)
        style.configure("Card.TLabel", background=dw.CARD, foreground=dw.INK)
        style.configure("Muted.TLabel", background=dw.CARD, foreground=dw.MUTED)
        style.configure("Next.TLabel", background=dw.AMBER_SOFT, foreground=dw.ROUTE_DARK,
                        font=(dw.FONT, 10, "bold"), padding=(8, 6))
        style.configure("TLabelframe", background=dw.BG, bordercolor=dw.LINE)
        style.configure("TLabelframe.Label", background=dw.BG, foreground=dw.NAVY,
                        font=(dw.FONT, 10, "bold"))
        style.configure("TNotebook", background=dw.BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 7), font=(dw.FONT, 10),
                        background=dw.LINE, foreground=dw.INK)
        style.map("TNotebook.Tab",
                  background=[("selected", dw.CARD)],
                  foreground=[("selected", dw.NAVY)])
        style.configure("TEntry", padding=5, fieldbackground="white")
        style.configure("TCombobox", padding=4)
        style.configure("TRadiobutton", background=dw.CARD, font=(dw.FONT, 10))

        style.configure("Treeview", rowheight=26, background="white",
                        fieldbackground="white", bordercolor=dw.LINE)
        style.configure("Treeview.Heading", font=(dw.FONT, 10, "bold"),
                        background=dw.NAVY, foreground="white", padding=5)
        style.map("Treeview.Heading", background=[("active", dw.BLUE)])
        style.map("Treeview", background=[("selected", dw.BLUE)],
                  foreground=[("selected", "white")])

        for name, bg, hover in (
            ("Accent", dw.FREE, "#23867a"),
            ("Danger", dw.USED, "#cf5c3f"),
            ("Primary", dw.BLUE, "#2f5a89"),
            ("Ghost", "#2b3a5c", "#3b4d75"),
        ):
            style.configure(f"{name}.TButton", background=bg, foreground="white",
                            font=(dw.FONT, 10, "bold"), padding=(12, 7),
                            borderwidth=0, focusthickness=0)
            style.map(f"{name}.TButton",
                      background=[("active", hover), ("pressed", hover)])

        style.configure("Soft.TButton", background=dw.LINE, foreground=dw.INK,
                        font=(dw.FONT, 10), padding=(10, 6), borderwidth=0)
        style.map("Soft.TButton", background=[("active", "#c4ccd6")])

    # ==================================================
    # MEMBANGUN TAMPILAN
    # ==================================================

    def _build_header(self):
        bar = tk.Frame(self.root, bg=dw.NAVY, padx=14, pady=10)
        bar.pack(side="top", fill="x")

        tk.Label(bar, text="P", bg=dw.BLUE, fg="white",
                 font=(dw.FONT, 16, "bold"), width=2).pack(side="left")
        titles = tk.Frame(bar, bg=dw.NAVY)
        titles.pack(side="left", padx=10)
        tk.Label(titles, text="Smart Parking Lot Simulator", bg=dw.NAVY, fg="white",
                 font=(dw.FONT, 14, "bold")).pack(anchor="w")
        tk.Label(titles, textvariable=self.clock_var, bg=dw.NAVY, fg="#9fb0cc",
                 font=(dw.FONT, 9)).pack(anchor="w")

        ttk.Button(bar, text="Simpan & keluar", style="Danger.TButton",
                   command=self.on_close).pack(side="right")
        ttk.Button(bar, text="Simpan (Ctrl+S)", style="Ghost.TButton",
                   command=self.on_save).pack(side="right", padx=6)
        ttk.Button(bar, text="Demo skenario", style="Ghost.TButton",
                   command=self.on_demo).pack(side="right")
        ttk.Button(bar, text="Undo (Ctrl+Z)", style="Primary.TButton",
                   command=self.on_undo).pack(side="right", padx=6)

    def _build_cards(self):
        row = ttk.Frame(self.root, padding=(12, 10, 12, 0))
        row.pack(side="top", fill="x")
        self.cards = {}

        for index, (key, caption, color) in enumerate((
            ("used", "Slot terisi", dw.USED),
            ("free", "Slot kosong", dw.FREE),
            ("queue", "Dalam antrean", dw.AMBER),
            ("income", "Pendapatan", dw.BLUE),
            ("undo", "Aksi bisa di-undo", dw.MUTED),
        )):
            row.columnconfigure(index, weight=1, uniform="card")
            card = tk.Frame(row, bg=dw.CARD, highlightthickness=1,
                            highlightbackground=dw.LINE)
            card.grid(row=0, column=index, sticky="ew", padx=(0, 8 if index < 4 else 0))
            stripe = tk.Frame(card, bg=color, width=5)
            stripe.pack(side="left", fill="y")
            inner = tk.Frame(card, bg=dw.CARD, padx=12, pady=6)
            inner.pack(side="left", fill="both", expand=True)
            value = tk.Label(inner, text="-", bg=dw.CARD, fg=dw.INK,
                             font=(dw.FONT, 18, "bold"), anchor="w")
            value.pack(anchor="w")
            tk.Label(inner, text=caption, bg=dw.CARD, fg=dw.MUTED,
                     font=(dw.FONT, 9), anchor="w").pack(anchor="w")
            self.cards[key] = (value, stripe)

    def _build_body(self):
        body = ttk.Panedwindow(self.root, orient="horizontal")
        body.pack(side="top", fill="both", expand=True, padx=12, pady=10)

        # ----- Kiri: denah parkir -----
        left = ttk.Frame(body, style="Card.TFrame", padding=8)
        body.add(left, weight=5)

        head = ttk.Frame(left, style="Card.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="Denah Area Parkir", style="Card.TLabel",
                  font=(dw.FONT, 12, "bold")).pack(side="left")
        ttk.Label(head, text="klik slot terisi untuk memilih plat", style="Muted.TLabel"
                  ).pack(side="right")

        self.denah = tk.Canvas(left, bg=dw.CARD, highlightthickness=0, width=560, height=520)
        self.denah.pack(fill="both", expand=True, pady=(6, 0))
        self.denah.bind("<Configure>", lambda _e: self._draw_denah())
        self.denah.bind("<Motion>", self._on_denah_motion)
        self.denah.bind("<Leave>", lambda _e: self._hide_tip())
        self.denah.bind("<Button-1>", self._on_denah_click)
        self.tip = dw.Tooltip(self.denah)

        legend = ttk.Frame(left, style="Card.TFrame")
        legend.pack(fill="x", pady=(6, 0))
        for text, bg in (("  kosong  ", dw.FREE_SOFT), ("  terisi  ", dw.USED_SOFT),
                         ("  cocok dengan pencarian  ", "#dbe7f5")):
            tk.Label(legend, text=text, bg=bg, fg=dw.INK, font=(dw.FONT, 9)
                     ).pack(side="left", padx=(0, 6))

        # ----- Kanan: tab -----
        self.tabs = ttk.Notebook(body)
        body.add(self.tabs, weight=6)

        self._build_tab_kendaraan()
        self._build_tab_antrean()
        self._build_tab_riwayat()
        self._build_tab_rute()
        self._build_tab_laporan()

    def _build_tab_kendaraan(self):
        tab = ttk.Frame(self.tabs, style="Card.TFrame", padding=14)
        self.tabs.add(tab, text="Kendaraan")
        tab.columnconfigure(1, weight=1)

        ttk.Label(tab, text="Plat nomor", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=4)
        self.plate_entry = ttk.Entry(tab, textvariable=self.plate_var, font=(dw.FONT, 12))
        self.plate_entry.grid(row=0, column=1, sticky="ew", pady=4)
        self.plate_entry.bind("<Return>", lambda _e: self.on_masuk())

        ttk.Label(tab, text="Kategori", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        kinds = ttk.Frame(tab, style="Card.TFrame")
        kinds.grid(row=1, column=1, sticky="w", pady=4)
        for category in CATEGORIES:
            ttk.Radiobutton(kinds, text=category.capitalize(), value=category,
                            variable=self.category_var).pack(side="left", padx=(0, 14))

        ttk.Label(tab, textvariable=self.next_slot_var, style="Next.TLabel"
                  ).grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 8))

        ttk.Label(tab, text="Lama parkir simulasi (jam)", style="Card.TLabel"
                  ).grid(row=3, column=0, sticky="w", pady=4)
        ttk.Entry(tab, textvariable=self.hours_var).grid(row=3, column=1, sticky="ew", pady=4)
        ttk.Label(tab, text="Kosongkan untuk memakai waktu nyata (hanya dipakai saat Keluar).",
                  style="Muted.TLabel").grid(row=4, column=0, columnspan=2, sticky="w")

        buttons = ttk.Frame(tab, style="Card.TFrame")
        buttons.grid(row=5, column=0, columnspan=2, sticky="w", pady=12)
        ttk.Button(buttons, text="Kendaraan masuk  (Enter)", style="Accent.TButton",
                   command=self.on_masuk).pack(side="left")
        ttk.Button(buttons, text="Kendaraan keluar  (Ctrl+Enter)", style="Primary.TButton",
                   command=self.on_keluar).pack(side="left", padx=6)
        ttk.Button(buttons, text="Cari plat", style="Soft.TButton",
                   command=self.on_cari).pack(side="left")

        ttk.Label(tab, text="Catatan aksi", style="Card.TLabel",
                  font=(dw.FONT, 10, "bold")).grid(row=6, column=0, columnspan=2, sticky="w")
        self.log_text = self._make_text(tab, row=7, columnspan=2)
        tab.rowconfigure(7, weight=1)

        for tag, color in (("masuk", dw.FREE), ("keluar", dw.BLUE), ("cari", dw.MUTED),
                           ("undo", dw.ROUTE_DARK), ("error", dw.USED), ("info", dw.MUTED)):
            self.log_text.tag_configure(tag, foreground=color, font=(dw.FONT, 10, "bold"))
        self.log_text.tag_configure("stamp", foreground=dw.MUTED, font=(dw.FONT, 9))
        self.log_text.configure(font=(dw.FONT, 10))

    def _build_tab_antrean(self):
        tab = ttk.Frame(self.tabs, style="Card.TFrame", padding=12)
        self.tabs.add(tab, text="Antrean & Undo")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)

        ttk.Label(tab, text="Queue antrean (FIFO): yang tiba lebih dulu dilayani lebih dulu",
                  style="Card.TLabel", font=(dw.FONT, 10, "bold")).grid(row=0, column=0, sticky="w")
        self.queue_canvas = tk.Canvas(tab, bg="#f8fafc", height=116, highlightthickness=1,
                                      highlightbackground=dw.LINE)
        self.queue_canvas.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.queue_canvas.bind("<Configure>", lambda _e: self._draw_queue())

        self.queue_tree = self._make_tree(
            tab, ("no", "plat", "kategori", "tiba"),
            ("No", "Plat", "Kategori", "Tiba"), (50, 160, 100, 140),
        )
        self.queue_tree.master.grid(row=2, column=0, sticky="nsew")

        ttk.Button(tab, text="Batalkan kendaraan terpilih dari antrean", style="Soft.TButton",
                   command=self.on_batal_antre).grid(row=3, column=0, sticky="w", pady=(8, 10))

        ttk.Label(tab, text="Stack audit: aksi paling atas yang dibatalkan saat Undo",
                  style="Card.TLabel", font=(dw.FONT, 10, "bold")).grid(row=4, column=0, sticky="w")
        self.stack_canvas = tk.Canvas(tab, bg="#f8fafc", height=190, highlightthickness=1,
                                      highlightbackground=dw.LINE)
        self.stack_canvas.grid(row=5, column=0, sticky="ew", pady=(4, 0))
        self.stack_canvas.bind("<Configure>", lambda _e: self._draw_stack())

    def _build_tab_riwayat(self):
        tab = ttk.Frame(self.tabs, style="Card.TFrame", padding=12)
        self.tabs.add(tab, text="Riwayat")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)

        search = ttk.Frame(tab, style="Card.TFrame")
        search.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(search, text="Saring plat:", style="Card.TLabel").pack(side="left")
        ttk.Entry(search, textvariable=self.filter_var, width=18).pack(side="left", padx=6)
        self.summary_label = ttk.Label(search, text="", style="Muted.TLabel")
        self.summary_label.pack(side="right")

        self.history_tree = self._make_tree(
            tab, ("waktu", "jenis", "plat", "kategori", "slot", "jam", "biaya"),
            ("Waktu", "Jenis", "Plat", "Kategori", "Slot", "Jam", "Biaya"),
            (120, 70, 100, 70, 60, 50, 90),
        )
        self.history_tree.master.grid(row=1, column=0, sticky="nsew")
        self.history_tree.tag_configure("MASUK", background=dw.FREE_SOFT)
        self.history_tree.tag_configure("KELUAR", background="#e5edf7")

        nav = ttk.Frame(tab, style="Card.TFrame")
        nav.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(nav, text="< Sebelumnya", style="Soft.TButton", command=self.on_prev).pack(side="left")
        ttk.Button(nav, text="Berikutnya >", style="Soft.TButton", command=self.on_next
                   ).pack(side="left", padx=6)
        self.history_label = ttk.Label(nav, text="", style="Card.TLabel")
        self.history_label.pack(side="left", padx=6)

    def _build_tab_rute(self):
        tab = ttk.Frame(self.tabs, style="Card.TFrame", padding=12)
        self.tabs.add(tab, text="Rute & Graph")
        tab.columnconfigure(1, weight=1)
        tab.columnconfigure(3, weight=1)
        tab.rowconfigure(2, weight=1)

        nodes = list(self.system.graph.adjacency)

        ttk.Label(tab, text="Asal", style="Card.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 6))
        ttk.Combobox(tab, textvariable=self.start_var, values=nodes, state="readonly"
                     ).grid(row=0, column=1, sticky="ew")
        ttk.Label(tab, text="Tujuan", style="Card.TLabel").grid(row=0, column=2, sticky="w", padx=(12, 6))
        ttk.Combobox(tab, textvariable=self.end_var, values=nodes, state="readonly"
                     ).grid(row=0, column=3, sticky="ew")

        buttons = ttk.Frame(tab, style="Card.TFrame")
        buttons.grid(row=1, column=0, columnspan=4, sticky="w", pady=8)
        ttk.Button(buttons, text="Rute terpendek (Dijkstra)", style="Accent.TButton",
                   command=self.on_rute).pack(side="left")
        ttk.Button(buttons, text="BFS", style="Primary.TButton",
                   command=lambda: self.on_traversal("bfs")).pack(side="left", padx=6)
        ttk.Button(buttons, text="DFS", style="Primary.TButton",
                   command=lambda: self.on_traversal("dfs")).pack(side="left")
        ttk.Button(buttons, text="Reset", style="Soft.TButton",
                   command=self.on_graph_reset).pack(side="left", padx=6)

        self.graph_canvas = tk.Canvas(tab, bg="#f8fafc", highlightthickness=1,
                                      highlightbackground=dw.LINE, height=300)
        self.graph_canvas.grid(row=2, column=0, columnspan=4, sticky="nsew")
        self.graph_canvas.bind("<Configure>", lambda _e: self._draw_graph())
        self.graph_canvas.bind("<Button-1>", lambda e: self._on_graph_click(e, self.start_var))
        self.graph_canvas.bind("<Button-3>", lambda e: self._on_graph_click(e, self.end_var))

        ttk.Label(tab, text="Klik kiri node = Asal, klik kanan node = Tujuan. "
                            "Warna node zona mengikuti tingkat keterisian.",
                  style="Muted.TLabel").grid(row=3, column=0, columnspan=4, sticky="w", pady=(4, 4))

        self.route_text = self._make_text(tab, row=4, columnspan=4, height=5)
        self.route_text.configure(font=(dw.FONT, 10))
        self._set_text(self.route_text, self.system.graph.describe())

    def _build_tab_laporan(self):
        tab = ttk.Frame(self.tabs, style="Card.TFrame", padding=12)
        self.tabs.add(tab, text="Laporan")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)

        ttk.Label(tab, text="Keterisian per zona", style="Card.TLabel",
                  font=(dw.FONT, 10, "bold")).grid(row=0, column=0, sticky="w")
        self.bars_canvas = tk.Canvas(tab, bg=dw.CARD, height=130, highlightthickness=0)
        self.bars_canvas.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        self.bars_canvas.bind("<Configure>", lambda _e: self._draw_bars())

        self.report_text = self._make_text(tab, row=2, columnspan=1)

    def _build_statusbar(self):
        ttk.Label(
            self.root, textvariable=self.status_var, relief="flat", anchor="w",
            padding=(12, 5), background=dw.NAVY, foreground="#c7d2e6",
        ).pack(side="bottom", fill="x")

    def _bind_keys(self):
        self.root.bind("<Control-z>", lambda _e: self.on_undo())
        self.root.bind("<Control-s>", lambda _e: self.on_save())
        self.root.bind("<Control-f>", lambda _e: self._focus_plate())
        self.root.bind("<Control-Return>", lambda _e: self.on_keluar())
        self.root.bind("<Escape>", lambda _e: self.plate_var.set(""))

    def _focus_plate(self):
        self.tabs.select(0)
        self.plate_entry.focus_set()
        self.plate_entry.selection_range(0, "end")

    # ==================================================
    # WIDGET BANTU
    # ==================================================

    def _make_text(self, parent, row, columnspan, height=8):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=columnspan, sticky="nsew", pady=(4, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        text = tk.Text(frame, height=height, wrap="word", font=MONO, state="disabled",
                       bg="#f8fafc", relief="flat", highlightthickness=1,
                       highlightbackground=dw.LINE, padx=8, pady=6)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        return text

    @staticmethod
    def _set_text(widget, content):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    @staticmethod
    def _make_tree(parent, columns, headings, widths):
        frame = ttk.Frame(parent)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")

        for column, heading, width in zip(columns, headings, widths):
            tree.heading(column, text=heading)
            tree.column(column, width=width, anchor="w")

        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        return tree

    def log(self, message, kind="info"):
        stamp = datetime.now().strftime("%H:%M:%S")
        box = self.log_text
        box.configure(state="normal")
        box.insert("end", f"{stamp}  ", "stamp")
        if message.startswith(">>"):
            _, verb, rest = (message.split(" ", 2) + ["", ""])[:3]
            box.insert("end", f">> {verb} ", kind)
            box.insert("end", rest + "\n")
        else:
            box.insert("end", message + "\n", kind if kind == "error" else "")
        box.see("end")
        box.configure(state="disabled")

    def _tick_clock(self):
        self.clock_var.set(datetime.now().strftime("%A, %d %B %Y  |  %H:%M:%S"))
        self._clock_job = self.root.after(1000, self._tick_clock)

    # ==================================================
    # MENYEGARKAN TAMPILAN
    # ==================================================

    def refresh(self):
        self._draw_denah()
        self._refresh_cards()
        self._refresh_queue()
        self._refresh_history()
        self._draw_stack()
        self._draw_bars()
        self._draw_graph()
        self._update_next_slot()
        self._set_text(self.report_text, self.system.report())

        total, occupied, free = self.system.lot.counts()
        self.status_var.set(
            f"Slot terisi {occupied}/{total}  |  kosong {free}  |  "
            f"antre {len(self.system.queue)}  |  "
            f"riwayat {len(self.system.history)} catatan  |  "
            f"data: {self.data_file}"
        )

    def _income(self):
        return sum(r["fee"] for r in self.system.history.to_list() if r["type"] == "KELUAR")

    def _refresh_cards(self):
        total, occupied, free = self.system.lot.counts()
        percent = round(100 * occupied / total) if total else 0

        values = {
            "used": (f"{occupied} / {total}", dw.usage_color(percent)),
            "free": (str(free), dw.FREE if free else dw.USED),
            "queue": (str(len(self.system.queue)),
                      dw.AMBER if len(self.system.queue) else dw.LINE),
            "income": (rupiah(self._income()), dw.BLUE),
            "undo": (str(len(self.system.audit)), dw.MUTED),
        }

        for key, (text, color) in values.items():
            label, stripe = self.cards[key]
            label.configure(text=text)
            stripe.configure(bg=color)

    def _update_next_slot(self):
        category = self.category_var.get()
        # _zone_order hanya membaca; dipakai agar prediksi sama dengan aturan sistem.
        slot = self.system.lot.find_available_slot(category, self.system._zone_order())

        if slot is None:
            self.next_slot_var.set(
                f"Slot {category} penuh: kendaraan berikutnya akan masuk antrean "
                f"(posisi {len(self.system.queue) + 1})."
            )
        else:
            self.next_slot_var.set(
                f"Slot berikutnya untuk {category}: {slot.slot_id} (Zona {slot.zone}), "
                "zona terdekat dari gerbang."
            )

    def _on_plate_change(self, *_):
        self._draw_denah()

    # ---------------- DENAH ----------------

    def _match(self, plate):
        needle = "".join(self.plate_var.get().split()).upper()
        return bool(needle) and plate is not None and needle in plate

    def _draw_denah(self):
        canvas = self.denah
        canvas.delete("all")

        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 300)
        pad, gate_h, gap, head_h = 10, 26, 12, 30

        zones = self.system.lot.zone_names
        stats = {s["zone"]: s for s in self.system.zone_stats()}
        rows = {z: math.ceil(len(self.system.lot.slots_in_zone(z)) / SLOTS_PER_ROW) for z in zones}
        total_rows = sum(rows.values()) or 1

        avail = height - 2 * pad - 2 * gate_h - len(zones) * (head_h + gap + 8)
        slot_h = max(58, min(104, avail / total_rows))
        slot_w = max(62, min(132, (width - 2 * pad - 24) / SLOTS_PER_ROW - 8))

        def gate(y, text):
            canvas.create_rectangle(pad, y, width - pad, y + gate_h, fill=dw.ASPHALT, outline="")
            for x in range(pad + 14, width - pad - 10, 38):
                canvas.create_line(x, y + gate_h / 2, x + 18, y + gate_h / 2, fill="#aab3be", width=2)
            label = canvas.create_text(width / 2, y + gate_h / 2, text=text, fill="white",
                                       font=(dw.FONT, 9, "bold"), tags="gate")
            x1, y1, x2, y2 = canvas.bbox(label)
            back = canvas.create_rectangle(x1 - 8, y + 3, x2 + 8, y + gate_h - 3,
                                           fill=dw.ASPHALT, outline="")
            canvas.tag_lower(back, label)

        gate(pad, "\u25bc  GERBANG MASUK  \u25bc")
        y = pad + gate_h + gap

        for zone in zones:
            stat = stats[zone]
            slots = self.system.lot.slots_in_zone(zone)
            band_h = head_h + rows[zone] * slot_h + 8

            canvas.create_rectangle(pad, y, width - pad, y + band_h, fill="#f6f8fb", outline=dw.LINE)
            canvas.create_text(pad + 10, y + head_h / 2 + 1, anchor="w", text=f"ZONA {zone}",
                               fill=dw.NAVY, font=(dw.FONT, 11, "bold"))
            canvas.create_text(pad + 78, y + head_h / 2 + 1, anchor="w", text=stat["category"],
                               fill=dw.VEHICLE_COLORS.get(stat["category"], dw.BLUE),
                               font=(dw.FONT, 10, "italic"))

            bar_w = 110
            bx = width - pad - 10 - bar_w
            canvas.create_text(bx - 8, y + head_h / 2 + 1, anchor="e",
                               text=f"{stat['used']}/{stat['total']} terisi",
                               fill=dw.MUTED, font=(dw.FONT, 9))
            canvas.create_rectangle(bx, y + 10, bx + bar_w, y + 20, fill=dw.LINE, outline="")
            canvas.create_rectangle(bx, y + 10, bx + bar_w * stat["percent"] / 100, y + 20,
                                    fill=dw.usage_color(stat["percent"]), outline="")

            for index, slot in enumerate(slots):
                col, row = index % SLOTS_PER_ROW, index // SLOTS_PER_ROW
                x1 = pad + 12 + col * (slot_w + 8)
                y1 = y + head_h + row * slot_h
                self._draw_slot(canvas, slot, x1, y1, slot_w - 0, slot_h - 8)

            y += band_h + gap

        gate(height - pad - gate_h, "GERBANG KELUAR  \u25bc")

    def _draw_slot(self, canvas, slot, x, y, w, h):
        tag = f"slot:{slot.slot_id}"
        free = slot.is_free
        hit = self._match(slot.plate)
        flashing = slot.slot_id in self._flash_ids and self._flash_on

        fill = dw.FREE_SOFT if free else dw.USED_SOFT
        outline = dw.FREE if free else dw.USED
        thick = 2

        if hit:
            fill, outline, thick = "#dbe7f5", dw.BLUE, 4
        if flashing:
            outline, thick = dw.AMBER, 5

        canvas.create_rectangle(x, y, x + w, y + h, fill=fill, outline=outline,
                                width=thick, tags=tag)
        canvas.create_text(x + 6, y + 5, anchor="nw", text=slot.slot_id, fill=dw.MUTED,
                           font=(dw.FONT, 8, "bold"), tags=tag)

        if free:
            canvas.create_text(x + w / 2, y + h * 0.43, text="P", fill="#9fd5cd",
                               font=(dw.FONT, int(h * 0.38), "bold"), tags=tag)
            canvas.create_text(x + w / 2, y + h - 10, text="kosong", fill=dw.FREE,
                               font=(dw.FONT, 8), tags=tag)
            return

        dw.draw_vehicle(canvas, x + w / 2, y + h * 0.46, slot.category, min(w, h) * 0.78, tags=tag)
        canvas.create_text(x + w / 2, y + h - 10, text=slot.plate, fill=dw.INK,
                           font=(dw.FONT, 9, "bold"), tags=tag)

    def _slot_at(self, event):
        for item in self.denah.find_overlapping(event.x, event.y, event.x, event.y)[::-1]:
            for tag in self.denah.gettags(item):
                if tag.startswith("slot:"):
                    return tag[5:]
        return None

    def _on_denah_motion(self, event):
        slot_id = self._slot_at(event)

        if slot_id is None:
            self._hide_tip()
            return

        if slot_id != self._hover_slot:
            self._hover_slot = slot_id
            self.tip.show(event, self._slot_info(slot_id))
        else:
            self.tip.move(event)

    def _hide_tip(self):
        self._hover_slot = None
        self.tip.hide()

    def _slot_info(self, slot_id):
        slot = self.system.lot.get_slot(slot_id)

        if slot.is_free:
            return f"Slot {slot.slot_id} kosong\nZona {slot.zone} ({slot.category})"

        info = self.system.find_vehicle(slot.plate)
        return (
            f"{slot.plate}  ({slot.category})\n"
            f"Slot {slot.slot_id} - Zona {slot.zone}\n"
            f"Masuk {info['entry_time']:%d-%m-%Y %H:%M}\n"
            f"Jika keluar sekarang: {info['hours']} jam, {rupiah(info['estimated_fee'])}"
        )

    def _on_denah_click(self, event):
        slot_id = self._slot_at(event)

        if slot_id is None:
            return

        slot = self.system.lot.get_slot(slot_id)

        if not slot.is_free:
            self.on_pick_plate(slot.plate)

    def _flash(self, slot_ids):
        if not slot_ids:
            return

        if self._flash_job is not None:
            self.root.after_cancel(self._flash_job)

        self._flash_ids = set(slot_ids)
        self._flash_step(0)

    def _flash_step(self, count):
        self._flash_on = count % 2 == 0 and count < FLASH_TICKS
        self._draw_denah()

        if count < FLASH_TICKS:
            self._flash_job = self.root.after(220, self._flash_step, count + 1)
        else:
            self._flash_ids = set()
            self._flash_job = None

    # ---------------- ANTREAN & STACK ----------------

    def _refresh_queue(self):
        tree = self.queue_tree
        tree.delete(*tree.get_children())

        for number, entry in enumerate(self.system.queue.items(), 1):
            tree.insert("", "end", values=(
                number,
                entry.vehicle.plate,
                entry.vehicle.category,
                f"{entry.arrival_time:%d-%m-%Y %H:%M}",
            ))

        self._draw_queue()

    def _draw_queue(self):
        canvas = self.queue_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        entries = self.system.queue.items()

        if not entries:
            canvas.create_text(width / 2, 58, text="Antrean kosong", fill=dw.MUTED,
                               font=(dw.FONT, 11, "italic"))
            return

        box_w, box_h, gap, top = 96, 54, 26, 38
        visible = max(1, int((width - 20) // (box_w + gap)))
        shown = entries[:visible]
        hidden = len(entries) - len(shown)

        for i, entry in enumerate(shown):
            x = 12 + i * (box_w + gap)
            color = dw.VEHICLE_COLORS.get(entry.vehicle.category, dw.BLUE)
            canvas.create_rectangle(x, top, x + box_w, top + box_h, fill="white",
                                    outline=color, width=2)
            canvas.create_rectangle(x, top, x + box_w, top + 18, fill=color, outline=color)
            canvas.create_text(x + box_w / 2, top + 9, text=entry.vehicle.category,
                               fill="white", font=(dw.FONT, 8, "bold"))
            canvas.create_text(x + box_w / 2, top + 32, text=entry.vehicle.plate,
                               fill=dw.INK, font=(dw.FONT, 10, "bold"))
            canvas.create_text(x + box_w / 2, top + 46, text=f"tiba {entry.arrival_time:%H:%M}",
                               fill=dw.MUTED, font=(dw.FONT, 8))

            if i < len(shown) - 1 or hidden:
                canvas.create_line(x + box_w + 4, top + box_h / 2, x + box_w + gap - 4,
                                   top + box_h / 2, fill=dw.MUTED, arrow="last", width=2)

            if i == 0:
                canvas.create_text(x, top - 14, anchor="w", text="DEPAN (dilayani dulu)",
                                   fill=dw.FREE, font=(dw.FONT, 9, "bold"))

        if len(entries) > 1 and hidden == 0:
            last_x = 12 + (len(shown) - 1) * (box_w + gap)
            canvas.create_text(last_x + box_w, top + box_h + 16, anchor="e", text="BELAKANG",
                               fill=dw.USED, font=(dw.FONT, 9, "bold"))

        if hidden:
            x = 12 + len(shown) * (box_w + gap) - gap + 8
            canvas.create_text(x, top + box_h / 2, anchor="w", text=f"+{hidden} lagi",
                               fill=dw.MUTED, font=(dw.FONT, 10, "bold"))

    @staticmethod
    def _describe_action(action):
        kind = action["type"]

        if kind == "ENTRY":
            return "MASUK", f"{action['plate']} -> {action['slot_id']}", dw.FREE
        if kind == "EXIT":
            return "KELUAR", f"{action['record']['vehicle'].plate} <- {action['slot_id']}", dw.BLUE
        if kind == "QUEUE":
            return "ANTRE", f"{action['plate']} masuk antrean", dw.AMBER
        if kind == "QUEUE_CANCEL":
            return "BATAL ANTRE", f"{action['entry'].vehicle.plate} keluar antrean", dw.USED

        return kind, "", dw.MUTED

    def _draw_stack(self):
        canvas = self.stack_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        items = self.system.audit.items()

        if not items:
            canvas.create_text(width / 2, 90, text="Stack kosong: belum ada aksi untuk di-undo",
                               fill=dw.MUTED, font=(dw.FONT, 11, "italic"))
            return

        row_h, max_rows, left = 28, 5, 70
        shown = items[:max_rows]

        for i, action in enumerate(shown):
            label, detail, color = self._describe_action(action)
            y = 8 + i * (row_h + 4)
            canvas.create_rectangle(left, y, width - 20, y + row_h, fill="white",
                                    outline=color, width=2)
            canvas.create_rectangle(left, y, left + 96, y + row_h, fill=color, outline=color)
            canvas.create_text(left + 48, y + row_h / 2, text=label, fill="white",
                               font=(dw.FONT, 9, "bold"))
            canvas.create_text(left + 108, y + row_h / 2, anchor="w", text=detail,
                               fill=dw.INK, font=(dw.FONT, 10))

            if i == 0:
                canvas.create_text(left - 8, y + row_h / 2, anchor="e", text="TOP \u25b6",
                                   fill=dw.USED, font=(dw.FONT, 9, "bold"))

        hidden = len(items) - len(shown)

        if hidden:
            canvas.create_text(left, 8 + max_rows * (row_h + 4) + 2, anchor="nw",
                               text=f"... +{hidden} aksi lebih lama", fill=dw.MUTED,
                               font=(dw.FONT, 9))

    # ---------------- RIWAYAT ----------------

    def _refresh_history(self):
        tree = self.history_tree
        tree.delete(*tree.get_children())

        needle = "".join(self.filter_var.get().split()).upper()
        records = self.system.history.to_list()
        shown = 0

        for index, record in enumerate(records):
            if needle and needle not in record["plate"]:
                continue

            keluar = record["type"] == "KELUAR"
            tree.insert("", "end", iid=str(index), tags=(record["type"],), values=(
                f"{record['time']:%d-%m-%Y %H:%M}",
                record["type"],
                record["plate"],
                record["category"],
                record["slot"],
                record["hours"] if keluar else "",
                rupiah(record["fee"]) if keluar else "",
            ))
            shown += 1

        self.summary_label.configure(
            text=f"{shown} dari {len(records)} catatan  |  pendapatan {rupiah(self._income())}"
        )
        self._update_history_label()

    def _update_history_label(self):
        history = self.system.history
        record = history.current_record()

        if record is None:
            self.history_label.configure(text="Riwayat masih kosong.")
            return

        self.history_label.configure(
            text=f"Catatan {history.position()}/{len(history)}: {format_record(record)}"
        )

        iid = str(history.position() - 1)

        if self.history_tree.exists(iid):
            self.history_tree.selection_set(iid)
            self.history_tree.see(iid)

    # ---------------- GRAPH ----------------

    @staticmethod
    def _empty_graph_state():
        return {"order": [], "mode": None, "dist": {}, "label": ""}

    def _graph_geometry(self):
        canvas = self.graph_canvas
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 200)
        layout = dw.graph_layout(self.system.graph.adjacency)
        points = {n: (x * width, y * height) for n, (x, y) in layout.items()}
        return width, height, points

    def _draw_graph(self):
        canvas = self.graph_canvas
        canvas.delete("all")
        _, _, points = self._graph_geometry()
        radius = 30
        state = self.graph_state
        order = state["order"]
        mode = state["mode"]

        route_edges = set()
        if mode == "route":
            route_edges = set(zip(order, order[1:]))

        stats = {f"Zona {s['zone']}": s for s in self.system.zone_stats()}

        for a, b, distance, both in dw.edge_pairs(self.system.graph.adjacency):
            lit = (a, b) in route_edges or (b, a) in route_edges
            color = dw.ROUTE_DARK if lit else "#9aa5b4"
            mx, my = dw.draw_arrow(canvas, points[a], points[b], radius, color,
                                   4 if lit else 2, both=both)
            dw.draw_label_chip(canvas, mx, my, f"{distance} m",
                               dw.ROUTE_DARK if lit else dw.MUTED,
                               bg=dw.AMBER_SOFT if lit else "white")

        for node, (x, y) in points.items():
            gate = node in (ENTRY_NODE, EXIT_NODE)
            fill = dw.NAVY if gate else dw.usage_color(stats[node]["percent"])
            outline, width = "white", 3

            if node in order:
                outline = dw.ROUTE_DARK if mode == "route" else dw.BLUE
                width = 5

            canvas.create_oval(x - radius, y - radius, x + radius, y + radius,
                               fill=fill, outline=outline, width=width)
            label = node.replace("Gerbang ", "Gerbang\n") if gate else node
            light = gate or stats[node]["percent"] < 35 or stats[node]["percent"] > 65
            canvas.create_text(x, y, text=label, fill="white" if light else dw.INK,
                               font=(dw.FONT, 9, "bold"), justify="center")

            if node in order:
                badge = order.index(node) + 1
                canvas.create_oval(x - radius - 6, y - radius - 6, x - radius + 14, y - radius + 14,
                                   fill=dw.ROUTE_DARK if mode == "route" else dw.BLUE,
                                   outline="white", width=2)
                canvas.create_text(x - radius + 4, y - radius + 4, text=str(badge), fill="white",
                                   font=(dw.FONT, 9, "bold"))

            if mode == "route" and node in state["dist"]:
                value = state["dist"][node]
                text = f"{value} m" if value != math.inf else "tak terjangkau"
                canvas.create_text(x + 8, y - radius - 12, text=text, fill=dw.MUTED,
                                   font=(dw.FONT, 8))

        if state["label"]:
            canvas.create_text(10, 10, anchor="nw", text=state["label"], fill=dw.NAVY,
                               font=(dw.FONT, 10, "bold"))

    def _on_graph_click(self, event, variable):
        _, _, points = self._graph_geometry()

        for node, (x, y) in points.items():
            if math.hypot(event.x - x, event.y - y) <= 32:
                variable.set(node)
                return

    def _animate(self, order, mode, label, dist=None):
        if self._anim_job is not None:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None

        self.graph_state = {"order": [], "mode": mode, "dist": dist or {}, "label": label}
        self._animate_step(list(order))

    def _animate_step(self, remaining):
        if not remaining:
            self._anim_job = None
            return

        self.graph_state["order"].append(remaining[0])
        self._draw_graph()
        self._anim_job = self.root.after(550, self._animate_step, remaining[1:])

    def on_graph_reset(self):
        if self._anim_job is not None:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None

        self.graph_state = self._empty_graph_state()
        self._draw_graph()
        self._set_text(self.route_text, self.system.graph.describe())

    # ---------------- LAPORAN ----------------

    def _draw_bars(self):
        canvas = self.bars_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        stats = self.system.zone_stats()
        left, right = 130, width - 70

        for i, stat in enumerate(stats):
            y = 10 + i * 38
            canvas.create_text(8, y + 12, anchor="w", text=f"Zona {stat['zone']} ({stat['category']})",
                               fill=dw.INK, font=(dw.FONT, 10))
            canvas.create_rectangle(left, y, right, y + 24, fill=dw.LINE, outline="")
            canvas.create_rectangle(left, y, left + (right - left) * stat["percent"] / 100, y + 24,
                                    fill=dw.usage_color(stat["percent"]), outline="")
            canvas.create_text(left + 8, y + 12, anchor="w", text=f"{stat['used']}/{stat['total']}",
                               fill="white" if stat["percent"] > 15 else dw.INK,
                               font=(dw.FONT, 9, "bold"))
            canvas.create_text(right + 8, y + 12, anchor="w", text=f"{stat['percent']}%",
                               fill=dw.INK, font=(dw.FONT, 10, "bold"))

    # ==================================================
    # AKSI
    # ==================================================

    def _do(self, func, mutates=True):
        """Menjalankan aksi sistem; kesalahan ditampilkan sebagai dialog."""
        try:
            result = func()
        except ValueError as err:
            self.log(str(err), "error")
            messagebox.showerror("Gagal", str(err), parent=self.root)
            return None

        if mutates:
            self._autosave()

        self.refresh()
        return result

    def _autosave(self):
        try:
            storage.save_json(self.system, self.data_file)
        except OSError as err:
            messagebox.showwarning(
                "Peringatan", f"Data gagal disimpan: {err}", parent=self.root
            )

    def on_pick_plate(self, plate):
        self.plate_var.set(plate)
        self.tabs.select(0)

    def on_masuk(self):
        plate = self.plate_var.get()
        category = self.category_var.get()

        res = self._do(lambda: self.system.arrive(plate, category))

        if res:
            self.log(">> MASUK " + describe_arrival(res), "masuk")
            self.plate_var.set("")

            if res["status"] == "parked":
                self._flash([res["slot"]])
            else:
                self.tabs.select(1)

    def on_keluar(self):
        plate = self.plate_var.get()
        hours_text = self.hours_var.get()

        res = self._do(
            lambda: self.system.depart(
                plate, departure_time(self.system, plate, hours_text)
            )
        )

        if res:
            self.log(">> KELUAR " + describe_departure(res), "keluar")
            self.plate_var.set("")
            self._flash([p["slot"] for p in res["promoted"]])

    def on_cari(self):
        plate = self.plate_var.get()
        info = self._do(lambda: self.system.find_vehicle(plate), mutates=False)

        if info:
            self.log(">> CARI " + describe_find(info), "cari")

            if info["status"] == "parked":
                self._flash([info["slot"]])

    def on_batal_antre(self):
        selected = self.queue_tree.selection()

        if not selected:
            messagebox.showinfo(
                "Antrean", "Pilih kendaraan di tabel antrean terlebih dahulu.",
                parent=self.root,
            )
            return

        plate = self.queue_tree.item(selected[0], "values")[1]
        res = self._do(lambda: self.system.cancel_waiting(plate))

        if res:
            self.log(
                f">> ANTREAN {res['plate']} (posisi {res['index']}) "
                "dikeluarkan dari antrean.", "undo",
            )

    def on_undo(self):
        res = self._do(self.system.undo)

        if res:
            self.log(">> UNDO " + res["message"], "undo")

    def on_prev(self):
        if self.system.history.previous() is None:
            messagebox.showinfo("Riwayat", "Sudah di catatan paling awal.", parent=self.root)

        self._update_history_label()

    def on_next(self):
        if self.system.history.next() is None:
            messagebox.showinfo("Riwayat", "Sudah di catatan paling akhir.", parent=self.root)

        self._update_history_label()

    def on_rute(self):
        start, end = self.start_var.get(), self.end_var.get()

        text = self._do(
            lambda: describe_route(self.system.graph, start, end),
            mutates=False,
        )

        if not text:
            return

        route, _ = self.system.graph.show_route(start, end)
        self._set_text(self.route_text, text)

        if route:
            self._animate(
                route, "route", f"Dijkstra: {start} \u2192 {end}",
                dist=self.system.graph.distances_from(start),
            )
        else:
            self.on_graph_reset()
            self._set_text(self.route_text, text)

    def on_traversal(self, kind):
        start = self.start_var.get()
        graph = self.system.graph

        order = self._do(
            lambda: graph.bfs(start) if kind == "bfs" else graph.dfs(start),
            mutates=False,
        )

        if order is None:
            return

        name, structure = (
            ("BFS (melebar)", "Queue") if kind == "bfs" else ("DFS (mendalam)", "Stack")
        )
        lines = [f"{name} dari {start}, memakai {structure}:", " -> ".join(order)]
        missed = [n for n in graph.adjacency if n not in order]
        lines.append(
            "Tidak terjangkau: " + ", ".join(missed) if missed else "Semua area dapat dijangkau."
        )
        self._set_text(self.route_text, "\n".join(lines))
        self._animate(order, "traversal", f"{name} dari {start}")

    def on_demo(self):
        buffer = io.StringIO()

        with contextlib.redirect_stdout(buffer):
            run_demo()

        window = tk.Toplevel(self.root)
        window.title("Demo Skenario")
        window.geometry("780x600")
        window.configure(bg=dw.BG)

        text = tk.Text(window, wrap="none", font=MONO, bg="#f8fafc", relief="flat",
                       padx=12, pady=10)
        scroll = ttk.Scrollbar(window, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)

        text.tag_configure("title", foreground=dw.NAVY, font=(dw.FONT, 12, "bold"))
        text.tag_configure("head", foreground=dw.BLUE, font=(dw.FONT, 10, "bold"))
        text.tag_configure("step", foreground=dw.ROUTE_DARK, font=(dw.FONT, 10, "bold"))
        text.tag_configure("ok", foreground=dw.FREE)
        text.tag_configure("sub", foreground=dw.MUTED)

        for line in buffer.getvalue().splitlines():
            if line.startswith("#####"):
                tag = "title"
            elif line.startswith("==="):
                tag = "head"
            elif line.startswith(">>"):
                tag = "step"
            elif line.startswith("->"):
                tag = "ok"
            elif line.startswith("   "):
                tag = "sub"
            else:
                tag = ""

            text.insert("end", line + "\n", tag)

        text.configure(state="disabled")

    def on_save(self):
        self._autosave()
        self.log("Data disimpan.", "info")

    def on_close(self):
        self._autosave()

        for job in (self._clock_job, self._flash_job, self._anim_job):
            if job is not None:
                self.root.after_cancel(job)

        self.root.destroy()


def main(data_file=DATA_FILE):
    root = tk.Tk()
    system, note = load_system(data_file)
    ParkingApp(root, system, data_file, note)
    root.mainloop()


if __name__ == "__main__":
    main()

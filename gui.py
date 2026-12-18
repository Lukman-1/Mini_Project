"""Smart Parking Lot Simulator - antarmuka GUI (Tkinter) untuk petugas parkir.

Jalankan dengan:  python gui.py
Logika sistem tetap memakai ParkingService; berkas ini hanya tampilan.
"""

import contextlib
import io
import tkinter as tk
from tkinter import messagebox, ttk

from main import DATA_FILE, format_record, run_demo
from models.data_model import CATEGORIES, rupiah
from services import storage
from services.presenter import (
    departure_time,
    describe_arrival,
    describe_departure,
    describe_find,
    describe_route,
    describe_traversal,
    load_system,
)
from structures.graph import ENTRY_NODE, EXIT_NODE


COLOR_FREE = "#c8e6c9"
COLOR_USED = "#ef9a9a"
MONO = "TkFixedFont"


class ParkingApp:
    def __init__(self, root, system, data_file=DATA_FILE, note=""):
        self.root = root
        self.system = system
        self.data_file = data_file

        root.title("Smart Parking Lot Simulator")
        root.geometry("1120x700")
        root.minsize(960, 600)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.plate_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.hours_var = tk.StringVar()
        self.status_var = tk.StringVar()
        self.start_var = tk.StringVar(value=ENTRY_NODE)
        self.end_var = tk.StringVar(value=EXIT_NODE)

        self._build_toolbar()
        self._build_body()
        self._build_statusbar()

        if note:
            self.log(note)

        self.refresh()

    # ==================================================
    # MEMBANGUN TAMPILAN
    # ==================================================

    def _build_toolbar(self):
        bar = ttk.Frame(self.root, padding=(8, 6))
        bar.pack(side="top", fill="x")

        ttk.Button(bar, text="Undo aksi terakhir", command=self.on_undo).pack(side="left")
        ttk.Button(bar, text="Demo skenario", command=self.on_demo).pack(side="left", padx=6)
        ttk.Button(bar, text="Simpan", command=self.on_save).pack(side="left")
        ttk.Button(bar, text="Simpan & keluar", command=self.on_close).pack(side="right")

    def _build_body(self):
        body = ttk.Frame(self.root, padding=8)
        body.pack(side="top", fill="both", expand=True)
        body.columnconfigure(0, weight=3, uniform="col")
        body.columnconfigure(1, weight=4, uniform="col")
        body.rowconfigure(0, weight=1)

        # ----- Kiri: denah parkir -----
        left = ttk.LabelFrame(body, text="Denah Area Parkir", padding=8)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.denah = ttk.Frame(left)
        self.denah.pack(fill="both", expand=True)

        legend = ttk.Frame(left)
        legend.pack(side="bottom", fill="x", pady=(8, 0))
        tk.Label(legend, text=" kosong ", bg=COLOR_FREE).pack(side="left")
        tk.Label(legend, text=" terisi ", bg=COLOR_USED).pack(side="left", padx=6)
        ttk.Label(legend, text="(klik slot terisi untuk mengisi plat)").pack(side="left")

        # ----- Kanan: tab -----
        self.tabs = ttk.Notebook(body)
        self.tabs.grid(row=0, column=1, sticky="nsew")

        self._build_tab_kendaraan()
        self._build_tab_antrean()
        self._build_tab_riwayat()
        self._build_tab_rute()
        self._build_tab_laporan()

    def _build_tab_kendaraan(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Kendaraan")
        tab.columnconfigure(1, weight=1)

        ttk.Label(tab, text="Plat nomor").grid(row=0, column=0, sticky="w", pady=3)
        entry = ttk.Entry(tab, textvariable=self.plate_var)
        entry.grid(row=0, column=1, sticky="ew", pady=3)
        entry.bind("<Return>", lambda _e: self.on_masuk())

        ttk.Label(tab, text="Kategori").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Combobox(
            tab, textvariable=self.category_var,
            values=list(CATEGORIES), state="readonly",
        ).grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Label(tab, text="Lama parkir simulasi (jam)").grid(row=2, column=0, sticky="w", pady=3)
        ttk.Entry(tab, textvariable=self.hours_var).grid(row=2, column=1, sticky="ew", pady=3)
        ttk.Label(
            tab, text="Kosongkan untuk memakai waktu nyata (hanya dipakai saat Keluar).",
            foreground="#666666",
        ).grid(row=3, column=0, columnspan=2, sticky="w")

        buttons = ttk.Frame(tab)
        buttons.grid(row=4, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Button(buttons, text="Kendaraan masuk", command=self.on_masuk).pack(side="left")
        ttk.Button(buttons, text="Kendaraan keluar", command=self.on_keluar).pack(side="left", padx=6)
        ttk.Button(buttons, text="Cari plat", command=self.on_cari).pack(side="left")

        ttk.Label(tab, text="Hasil / catatan aksi").grid(row=5, column=0, columnspan=2, sticky="w")
        self.log_text = self._make_text(tab, row=6, columnspan=2)
        tab.rowconfigure(6, weight=1)

    def _build_tab_antrean(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Antrean")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)

        self.queue_tree = self._make_tree(
            tab, ("no", "plat", "kategori", "tiba"),
            ("No", "Plat", "Kategori", "Tiba"), (50, 160, 100, 140),
        )
        self.queue_tree.master.grid(row=0, column=0, sticky="nsew")

        ttk.Button(
            tab, text="Batalkan kendaraan terpilih dari antrean",
            command=self.on_batal_antre,
        ).grid(row=1, column=0, sticky="w", pady=(8, 0))

    def _build_tab_riwayat(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Riwayat")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)

        self.history_tree = self._make_tree(
            tab, ("waktu", "jenis", "plat", "kategori", "slot", "jam", "biaya"),
            ("Waktu", "Jenis", "Plat", "Kategori", "Slot", "Jam", "Biaya"),
            (120, 70, 100, 70, 60, 50, 90),
        )
        self.history_tree.master.grid(row=0, column=0, sticky="nsew")

        nav = ttk.Frame(tab)
        nav.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(nav, text="< Sebelumnya", command=self.on_prev).pack(side="left")
        ttk.Button(nav, text="Berikutnya >", command=self.on_next).pack(side="left", padx=6)
        self.history_label = ttk.Label(nav, text="")
        self.history_label.pack(side="left", padx=6)

    def _build_tab_rute(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Rute")
        tab.columnconfigure(1, weight=1)

        nodes = list(self.system.graph.adjacency)

        ttk.Label(tab, text="Asal").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Combobox(
            tab, textvariable=self.start_var, values=nodes, state="readonly",
        ).grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Label(tab, text="Tujuan").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Combobox(
            tab, textvariable=self.end_var, values=nodes, state="readonly",
        ).grid(row=1, column=1, sticky="ew", pady=3)

        buttons = ttk.Frame(tab)
        buttons.grid(row=2, column=0, columnspan=2, sticky="w", pady=8)
        ttk.Button(buttons, text="Rute terpendek (Dijkstra)", command=self.on_rute).pack(side="left")
        ttk.Button(buttons, text="Telusuri BFS / DFS dari asal", command=self.on_traversal).pack(side="left", padx=6)

        self.route_text = self._make_text(tab, row=3, columnspan=2)
        tab.rowconfigure(3, weight=1)

        self._set_text(self.route_text, self.system.graph.describe())

    def _build_tab_laporan(self):
        tab = ttk.Frame(self.tabs, padding=10)
        self.tabs.add(tab, text="Laporan")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)

        self.report_text = self._make_text(tab, row=0, columnspan=1)

    def _build_statusbar(self):
        ttk.Label(
            self.root, textvariable=self.status_var,
            relief="sunken", anchor="w", padding=(8, 3),
        ).pack(side="bottom", fill="x")

    # ==================================================
    # WIDGET BANTU
    # ==================================================

    def _make_text(self, parent, row, columnspan):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=columnspan, sticky="nsew", pady=(4, 0))
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        text = tk.Text(frame, height=8, wrap="word", font=MONO, state="disabled")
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

    def log(self, message):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    # ==================================================
    # MENYEGARKAN TAMPILAN
    # ==================================================

    def refresh(self):
        self._refresh_denah()
        self._refresh_queue()
        self._refresh_history()
        self._set_text(self.report_text, self.system.report())

        total, occupied, free = self.system.lot.counts()
        self.status_var.set(
            f"Slot terisi {occupied}/{total} | kosong {free} | "
            f"antre {len(self.system.queue)} | "
            f"riwayat {len(self.system.history)} catatan"
        )

    def _refresh_denah(self):
        for child in self.denah.winfo_children():
            child.destroy()

        stats = {s["zone"]: s for s in self.system.zone_stats()}

        for zone in self.system.lot.zone_names:
            stat = stats[zone]

            box = ttk.LabelFrame(
                self.denah,
                text=(
                    f"Zona {zone} ({stat['category']}) - "
                    f"terisi {stat['used']}/{stat['total']}"
                ),
                padding=6,
            )
            box.pack(fill="x", pady=(0, 8))

            for column, slot in enumerate(self.system.lot.slots_in_zone(zone)):
                tile = tk.Label(
                    box,
                    text=f"{slot.slot_id}\n{slot.plate or 'kosong'}",
                    width=10, height=3,
                    bg=COLOR_FREE if slot.is_free else COLOR_USED,
                    relief="ridge", borderwidth=2,
                )
                tile.grid(row=column // 5, column=column % 5, padx=2, pady=2)

                if not slot.is_free:
                    tile.bind(
                        "<Button-1>",
                        lambda _e, plate=slot.plate: self.on_pick_plate(plate),
                    )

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

    def _refresh_history(self):
        tree = self.history_tree
        tree.delete(*tree.get_children())

        for record in self.system.history.to_list():
            keluar = record["type"] == "KELUAR"

            tree.insert("", "end", values=(
                f"{record['time']:%d-%m-%Y %H:%M}",
                record["type"],
                record["plate"],
                record["category"],
                record["slot"],
                record["hours"] if keluar else "",
                rupiah(record["fee"]) if keluar else "",
            ))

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

        rows = self.history_tree.get_children()
        index = history.position() - 1

        if 0 <= index < len(rows):
            self.history_tree.selection_set(rows[index])
            self.history_tree.see(rows[index])

    # ==================================================
    # AKSI
    # ==================================================

    def _do(self, func, mutates=True):
        """Menjalankan aksi sistem; kesalahan ditampilkan sebagai dialog."""
        try:
            result = func()
        except ValueError as err:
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
            self.log(">> MASUK: " + describe_arrival(res))
            self.plate_var.set("")

    def on_keluar(self):
        plate = self.plate_var.get()
        hours_text = self.hours_var.get()

        res = self._do(
            lambda: self.system.depart(
                plate, departure_time(self.system, plate, hours_text)
            )
        )

        if res:
            self.log(">> KELUAR: " + describe_departure(res))
            self.plate_var.set("")

    def on_cari(self):
        plate = self.plate_var.get()
        info = self._do(lambda: self.system.find_vehicle(plate), mutates=False)

        if info:
            self.log(">> CARI: " + describe_find(info))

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
                f">> ANTREAN: {res['plate']} (posisi {res['index']}) "
                "dikeluarkan dari antrean."
            )

    def on_undo(self):
        res = self._do(self.system.undo)

        if res:
            self.log(">> UNDO: " + res["message"])

    def on_prev(self):
        if self.system.history.previous() is None:
            messagebox.showinfo("Riwayat", "Sudah di catatan paling awal.", parent=self.root)

        self._update_history_label()

    def on_next(self):
        if self.system.history.next() is None:
            messagebox.showinfo("Riwayat", "Sudah di catatan paling akhir.", parent=self.root)

        self._update_history_label()

    def on_rute(self):
        text = self._do(
            lambda: describe_route(
                self.system.graph, self.start_var.get(), self.end_var.get()
            ),
            mutates=False,
        )

        if text:
            self._set_text(self.route_text, text)

    def on_traversal(self):
        text = self._do(
            lambda: describe_traversal(self.system.graph, self.start_var.get()),
            mutates=False,
        )

        if text:
            self._set_text(self.route_text, text)

    def on_demo(self):
        buffer = io.StringIO()

        with contextlib.redirect_stdout(buffer):
            run_demo()

        window = tk.Toplevel(self.root)
        window.title("Demo Skenario")
        window.geometry("720x560")

        text = tk.Text(window, wrap="none", font=MONO)
        text.insert("1.0", buffer.getvalue())
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)

    def on_save(self):
        self._autosave()
        self.log("Data disimpan.")

    def on_close(self):
        self._autosave()
        self.root.destroy()


def main(data_file=DATA_FILE):
    root = tk.Tk()
    system, note = load_system(data_file)
    ParkingApp(root, system, data_file, note)
    root.mainloop()


if __name__ == "__main__":
    main()

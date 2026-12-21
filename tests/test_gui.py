"""Uji ringan GUI Tkinter. Dilewati otomatis bila tidak ada layar/tkinter."""

import os
import tempfile
import unittest

try:
    import tkinter as tk
except ImportError:  # pragma: no cover
    tk = None

import gui_draw
from services.project_service import ParkingService
from structures.graph import ENTRY_NODE, EXIT_NODE, build_default_graph


class TestGuiDraw(unittest.TestCase):
    def test_blend_dan_usage_color(self):
        self.assertEqual(gui_draw.blend("#000000", "#ffffff", 0), "#000000")
        self.assertEqual(gui_draw.blend("#000000", "#ffffff", 1), "#ffffff")
        self.assertEqual(gui_draw.usage_color(0), gui_draw.FREE)
        self.assertEqual(gui_draw.usage_color(100), gui_draw.USED)

    def test_layout_memuat_semua_node(self):
        graph = build_default_graph(["A", "B", "C"])
        layout = gui_draw.graph_layout(graph.adjacency)

        self.assertEqual(set(layout), set(graph.adjacency))
        self.assertLess(layout[ENTRY_NODE][0], layout["Zona A"][0])
        self.assertGreater(layout[EXIT_NODE][1], layout["Zona A"][1])

    def test_edge_pairs_menggabungkan_jalur_dua_arah(self):
        graph = build_default_graph(["A", "B", "C"])
        pairs = gui_draw.edge_pairs(graph.adjacency)

        # 1 masuk + 2 antar-zona (dua arah) + 3 ke keluar = 6 garis, bukan 8
        self.assertEqual(len(pairs), 6)
        self.assertEqual(sum(1 for p in pairs if p[3]), 2)


@unittest.skipIf(tk is None, "tkinter tidak tersedia")
class TestParkingApp(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("tidak ada layar (DISPLAY)")

        import gui

        self.tmp = tempfile.mkdtemp()
        self.data = os.path.join(self.tmp, "data.json")
        self.system = ParkingService()
        self.app = gui.ParkingApp(self.root, self.system, self.data)
        self.root.update()

    def tearDown(self):
        self.app.on_close()

    def test_masuk_keluar_memperbarui_kartu(self):
        self.app.plate_var.set("B1234XY")
        self.app.on_masuk()
        self.assertEqual(self.app.cards["used"][0].cget("text"), "1 / 14")

        self.app.plate_var.set("B1234XY")
        self.app.hours_var.set("2")
        self.app.on_keluar()
        self.assertEqual(self.app.cards["used"][0].cget("text"), "0 / 14")
        self.assertEqual(self.app.cards["income"][0].cget("text"), "Rp10.000")

    def test_undo_mengembalikan_kendaraan(self):
        self.app.plate_var.set("B1234XY")
        self.app.on_masuk()
        self.app.on_undo()
        self.assertEqual(self.app.cards["used"][0].cget("text"), "0 / 14")

    def test_prediksi_slot_berikutnya(self):
        self.app.category_var.set("motor")
        self.assertIn("B01", self.app.next_slot_var.get())

    def test_animasi_rute_mengisi_urutan(self):
        self.app.start_var.set(ENTRY_NODE)
        self.app.end_var.set("Zona C")
        self.app.on_rute()

        for _ in range(20):
            self.root.update()
            self.root.after(0)
            if len(self.app.graph_state["order"]) == 4:
                break
            self.root.after(120)
            self.root.update()

        self.app.on_graph_reset()
        self.assertEqual(self.app.graph_state["order"], [])


if __name__ == "__main__":
    unittest.main()

import random
import unittest
from datetime import datetime, timedelta

from structures.graph import ENTRY_NODE, EXIT_NODE, ParkingGraph, zone_node
from structures.linked_list import ParkingHistory
from services.project_service import ParkingService

T0 = datetime(2026, 11, 16, 8, 0)


def small_system():
    return ParkingService({"A": ("mobil", 2), "B": ("motor", 1)})


class TestParking(unittest.TestCase):
    def test_contoh_skenario(self):
        s = small_system()
        self.assertEqual(s.arrive("B123", "mobil", T0)["slot"], "A01")
        self.assertEqual(s.arrive("B456", "mobil", T0)["slot"], "A02")
        s.depart("B123", T0 + timedelta(hours=1))
        self.assertTrue(s.lot.get_slot("A01").is_free)
        self.assertEqual(s.arrive("B789", "mobil", T0)["slot"], "A01")

    def test_plat_aktif_tidak_boleh_masuk_dua_kali(self):
        s = small_system()
        s.arrive("B123", "mobil", T0)
        with self.assertRaises(ValueError):
            s.arrive("b 123", "mobil", T0)  # normalisasi plat
        s.arrive("B2", "mobil", T0)
        s.arrive("B3", "mobil", T0)  # masuk antrean
        with self.assertRaises(ValueError):
            s.arrive("B3", "mobil", T0)  # sudah di antrean
        self.assertTrue(s.is_consistent())

    def test_slot_terisi_tidak_diberikan_ke_kendaraan_lain(self):
        s = small_system()
        s.arrive("B1", "mobil", T0)
        s.arrive("B2", "mobil", T0)
        res = s.arrive("B3", "mobil", T0)
        self.assertEqual(res["status"], "queued")
        with self.assertRaises(ValueError):
            s.lot.occupy("A01", "B3")
        self.assertEqual({r["slot_id"] for r in s.registry.active.values()}, {"A01", "A02"})

    def test_kategori_sesuai_slot(self):
        s = small_system()
        self.assertEqual(s.arrive("D1", "motor", T0)["slot"], "B01")
        self.assertEqual(s.arrive("D2", "motor", T0)["status"], "queued")

    def test_keluar_harus_punya_catatan_aktif(self):
        s = small_system()
        with self.assertRaises(ValueError):
            s.depart("B999", T0)
        s.arrive("B1", "mobil", T0)
        s.depart("B1", T0 + timedelta(hours=1))
        with self.assertRaises(ValueError):
            s.depart("B1", T0 + timedelta(hours=2))

    def test_antrean_fifo(self):
        s = ParkingService({"A": ("mobil", 1)})
        s.arrive("X1", "mobil", T0)
        for p in ("Q1", "Q2", "Q3"):
            s.arrive(p, "mobil", T0)
        self.assertEqual(s.depart("X1", T0 + timedelta(hours=1))["promoted"][0]["plate"], "Q1")
        self.assertEqual(s.depart("Q1", T0 + timedelta(hours=2))["promoted"][0]["plate"], "Q2")
        self.assertEqual(s.depart("Q2", T0 + timedelta(hours=3))["promoted"][0]["plate"], "Q3")

    def test_konsistensi_acak(self):
        rng = random.Random(7)
        s = ParkingService()
        now, plates = T0, [f"P{i}" for i in range(30)]
        for _ in range(500):
            now += timedelta(minutes=rng.randint(1, 90))
            op = rng.choice(["in", "in", "out", "undo"])
            try:
                if op == "in":
                    s.arrive(rng.choice(plates), rng.choice(["mobil", "motor"]), now)
                elif op == "out":
                    s.depart(rng.choice(plates), now)
                else:
                    s.undo()
            except ValueError:
                pass
            total, occ, free = s.lot.counts()
            self.assertEqual(occ + free, total)
            self.assertEqual(occ, len(s.registry.active_plates))
            self.assertTrue(s.is_consistent())

    def test_undo_masuk_dan_keluar(self):
        s = small_system()
        s.arrive("B1", "mobil", T0)
        s.undo()
        self.assertTrue(s.lot.get_slot("A01").is_free)
        self.assertFalse(s.registry.is_active("B1"))
        self.assertEqual(len(s.history), 0)

        s.arrive("B1", "mobil", T0)
        s.depart("B1", T0 + timedelta(hours=1))
        s.undo()
        self.assertEqual(s.lot.get_slot("A01").plate, "B1")
        self.assertTrue(s.registry.is_active("B1"))
        self.assertEqual(len(s.history), 1)
        self.assertTrue(s.is_consistent())

    def test_undo_dibatasi_transaksi_lanjutan(self):
        s = ParkingService({"A": ("mobil", 1)})
        s.arrive("B1", "mobil", T0)
        s.arrive("B2", "mobil", T0)  # antre
        s.depart("B1", T0 + timedelta(hours=1))  # B2 otomatis masuk
        self.assertEqual(s.undo()["type"], "ENTRY")  # transaksi lanjutan dibatalkan lebih dulu
        self.assertTrue(s.queue.contains("B2"))
        self.assertEqual(s.undo()["type"], "EXIT")  # baru keluar B1 dapat dibatalkan
        self.assertEqual(s.lot.get_slot("A01").plate, "B1")
        self.assertTrue(s.is_consistent())
        s.undo()  # membatalkan antrean B2
        s.undo()  # membatalkan masuk B1
        with self.assertRaises(ValueError):
            s.undo()

    def test_tarif(self):
        s = small_system()
        s.arrive("B1", "mobil", T0)
        s.arrive("D1", "motor", T0)
        self.assertEqual(s.depart("B1", T0 + timedelta(hours=2, minutes=30))["fee"], 15000)
        self.assertEqual(s.depart("D1", T0 + timedelta(minutes=5))["fee"], 2000)
        with self.assertRaises(ValueError):
            s.arrive("B9", "mobil", T0)
            s.depart("B9", T0 - timedelta(hours=1))
        self.assertTrue(s.registry.is_active("B9"))  # gagal keluar tidak mengubah state

    def test_riwayat_doubly_linked_list(self):
        h = ParkingHistory()
        self.assertIsNone(h.previous())
        for i in range(3):
            h.append({"n": i})
        self.assertEqual(h.current_record()["n"], 2)
        self.assertEqual(h.previous()["n"], 1)
        self.assertEqual(h.previous()["n"], 0)
        self.assertIsNone(h.previous())
        self.assertEqual(h.next()["n"], 1)
        self.assertEqual([r["n"] for r in h.to_list(reverse=True)], [2, 1, 0])
        self.assertEqual(h.position(), 2)

    def test_graph_rute(self):
        s = ParkingService()
        route, dist = s.graph.show_route(ENTRY_NODE, zone_node("C"))
        self.assertEqual(route, [ENTRY_NODE, "Zona A", "Zona B", "Zona C"])
        self.assertEqual(dist, 40)
        route, _ = s.graph.show_route("Zona C", EXIT_NODE)
        self.assertEqual(route, ["Zona C", EXIT_NODE])
        g = ParkingGraph()
        g.add_zone("X")
        g.add_zone("Y")
        self.assertEqual(g.show_route("X", "Y")[0], [])

    def test_zona_terdekat_diisi_dulu(self):
        s = ParkingService()
        slots = [s.arrive(f"M{i}", "mobil", T0)["slot"] for i in range(6)]
        self.assertEqual(slots, ["A01", "A02", "A03", "A04", "A05", "C01"])


if __name__ == "__main__":
    unittest.main()

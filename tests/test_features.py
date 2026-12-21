import csv
import os
import tempfile
import unittest
from datetime import datetime, timedelta

from services import storage
from services.project_service import ParkingService

T0 = datetime(2026, 11, 16, 8, 0)


def one_slot():
    return ParkingService({"A": ("mobil", 1), "B": ("motor", 1)})


class TestCancelAndFind(unittest.TestCase):
    def test_batal_antre_dan_undo_mengembalikan_posisi(self):
        s = one_slot()
        s.arrive("X1", "mobil", T0)
        for p in ("Q1", "Q2", "Q3"):
            s.arrive(p, "mobil", T0)
        self.assertEqual(s.cancel_waiting("q2")["index"], 2)
        self.assertEqual([e.vehicle.plate for e in s.queue.items()], ["Q1", "Q3"])
        self.assertEqual(s.undo()["type"], "QUEUE_CANCEL")
        self.assertEqual([e.vehicle.plate for e in s.queue.items()], ["Q1", "Q2", "Q3"])
        self.assertTrue(s.is_consistent())

    def test_batal_antre_plat_tidak_ada(self):
        with self.assertRaises(ValueError):
            one_slot().cancel_waiting("ZZ9")

    def test_batal_antre_menjaga_fifo(self):
        s = one_slot()
        s.arrive("X1", "mobil", T0)
        for p in ("Q1", "Q2"):
            s.arrive(p, "mobil", T0)
        s.cancel_waiting("Q1")
        self.assertEqual(s.depart("X1", T0 + timedelta(hours=1))["promoted"][0]["plate"], "Q2")

    def test_cari_kendaraan(self):
        s = one_slot()
        s.arrive("B1", "mobil", T0)
        s.arrive("B2", "mobil", T0)
        parked = s.find_vehicle("b 1", T0 + timedelta(hours=2, minutes=10))
        self.assertEqual((parked["status"], parked["slot"], parked["hours"], parked["estimated_fee"]),
                         ("parked", "A01", 3, 15000))
        self.assertEqual(s.find_vehicle("B2")["position"], 1)
        self.assertEqual(s.find_vehicle("NOPE")["status"], "none")
        self.assertEqual(len(s.history), 1)  # pencarian tidak mengubah data

    def test_statistik_zona(self):
        s = ParkingService()
        for i in range(3):
            s.arrive(f"M{i}", "mobil", T0)
        a = s.zone_stats()[0]
        self.assertEqual((a["zone"], a["used"], a["free"], a["percent"]), ("A", 3, 2, 60))
        self.assertIn("60%", s.report())


class TestStorage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "data", "p.json")

    def tearDown(self):
        self.tmp.cleanup()

    def _busy_system(self):
        s = one_slot()
        s.arrive("B1", "mobil", T0)
        s.arrive("B2", "mobil", T0 + timedelta(minutes=5))  # antre
        s.arrive("D1", "motor", T0 + timedelta(minutes=6))
        s.depart("D1", T0 + timedelta(hours=1))
        return s

    def test_simpan_dan_muat(self):
        s = self._busy_system()
        storage.save_json(s, self.path)
        loaded = one_slot()
        self.assertTrue(storage.load_json(loaded, self.path))
        self.assertEqual(loaded.lot.get_slot("A01").plate, "B1")
        self.assertEqual([e.vehicle.plate for e in loaded.queue.items()], ["B2"])
        self.assertEqual([r["type"] for r in loaded.history.to_list()], ["MASUK", "MASUK", "KELUAR"])
        self.assertEqual(loaded.history.to_list()[-1]["fee"], 2000)
        self.assertTrue(loaded.is_consistent())
        # sistem hasil muat tetap bekerja normal
        res = loaded.depart("B1", T0 + timedelta(hours=2))
        self.assertEqual(res["promoted"][0]["plate"], "B2")

    def test_muat_file_tidak_ada(self):
        self.assertFalse(storage.load_json(one_slot(), self.path))

    def test_muat_ke_sistem_tidak_kosong_ditolak(self):
        s = self._busy_system()
        storage.save_json(s, self.path)
        with self.assertRaises(ValueError):
            storage.load_json(s, self.path)

    def test_muat_slot_tidak_dikenal_ditolak(self):
        storage.save_json(self._busy_system(), self.path)
        with self.assertRaises(ValueError):
            storage.load_json(ParkingService({"Z": ("mobil", 1)}), self.path)

    def test_ekspor_csv(self):
        s = self._busy_system()
        out = os.path.join(self.tmp.name, "r.csv")
        self.assertEqual(storage.export_history_csv(s, out), 3)
        with open(out, newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0][:3], ["waktu", "jenis", "plat"])
        self.assertEqual(rows[3][1:3], ["KELUAR", "D1"])
        self.assertEqual(rows[3][6], "2000")




class TestCli(unittest.TestCase):

    def test_sesi_cli_end_to_end(self):
        import builtins
        import contextlib
        import io

        import main

        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "d.json")
            inputs = iter([
                "2", "B1234", "mobil", "",
                "9", "B1234", "",
                "3", "B1234", "2", "",
                "0"
            ])

            original = builtins.input
            builtins.input = lambda prompt="": next(inputs)

            out = io.StringIO()

            try:
                with contextlib.redirect_stdout(out):
                    main.main(data_file=path, pause=True)
            finally:
                builtins.input = original

            text = out.getvalue()

            self.assertIn("menempati slot A01", text)
            self.assertIn("biaya Rp10.000", text)

            # Sesi kedua memuat data sebelumnya
            inputs = iter(["0"])
            builtins.input = lambda prompt="": next(inputs)

            out = io.StringIO()

            try:
                with contextlib.redirect_stdout(out):
                    main.main(data_file=path, pause=False)
            finally:
                builtins.input = original

            self.assertIn("2 catatan riwayat", out.getvalue())


if __name__ == "__main__":
    unittest.main()

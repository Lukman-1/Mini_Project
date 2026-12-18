"""Pengujian fungsi bantu tampilan GUI (tanpa membuka jendela)."""

import os
import tempfile
import unittest
from datetime import datetime, timedelta

from services import presenter, storage
from services.project_service import ParkingService
from structures.graph import ENTRY_NODE, EXIT_NODE


T0 = datetime(2026, 11, 16, 8, 0)


class ParseHoursTests(unittest.TestCase):
    def test_empty_means_real_time(self):
        self.assertIsNone(presenter.parse_hours("  "))

    def test_comma_and_dot(self):
        self.assertEqual(presenter.parse_hours("2,5"), 2.5)
        self.assertEqual(presenter.parse_hours("2.5"), 2.5)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            presenter.parse_hours("abc")

        with self.assertRaises(ValueError):
            presenter.parse_hours("-1")


class DescribeTests(unittest.TestCase):
    def setUp(self):
        self.system = ParkingService()

    def test_departure_time_uses_entry_time(self):
        self.system.arrive("B1XY", "mobil", T0)
        got = presenter.departure_time(self.system, "b1xy", "2")
        self.assertEqual(got, T0 + timedelta(hours=2))

    def test_departure_time_unknown_plate_is_none(self):
        self.assertIsNone(presenter.departure_time(self.system, "ZZ9", "2"))

    def test_arrival_and_departure_text(self):
        res = self.system.arrive("B1XY", "mobil", T0)
        self.assertIn("slot A01", presenter.describe_arrival(res))

        out = self.system.depart("B1XY", T0 + timedelta(hours=2, minutes=1))
        text = presenter.describe_departure(out)
        self.assertIn("3 jam", text)
        self.assertIn("Rp15.000", text)

    def test_queue_text(self):
        for i in range(6):
            res = self.system.arrive(f"M{i}", "motor", T0)

        self.assertEqual(res["status"], "queued")
        self.assertIn("antrean posisi 1", presenter.describe_arrival(res))

    def test_find_text(self):
        self.system.arrive("B1XY", "mobil", T0)
        info = self.system.find_vehicle("B1XY", T0 + timedelta(hours=1))
        self.assertIn("sedang parkir", presenter.describe_find(info))

        info = self.system.find_vehicle("NONE1")
        self.assertIn("tidak ditemukan", presenter.describe_find(info))

    def test_route_and_traversal(self):
        graph = self.system.graph
        self.assertIn("Dijkstra", presenter.describe_route(graph, ENTRY_NODE, EXIT_NODE))
        text = presenter.describe_traversal(graph, ENTRY_NODE)
        self.assertIn("BFS", text)
        self.assertIn("DFS", text)


class LoadSystemTests(unittest.TestCase):
    def test_missing_file_starts_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            system, note = presenter.load_system(os.path.join(folder, "x.json"))

        self.assertEqual(note, "")
        self.assertEqual(len(system.registry.active), 0)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            system = ParkingService()
            system.arrive("B1XY", "mobil", T0)
            storage.save_json(system, path)

            loaded, note = presenter.load_system(path)

        self.assertIn("1 kendaraan parkir", note)
        self.assertTrue(loaded.registry.is_active("B1XY"))

    def test_corrupt_file_falls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "bad.json")

            with open(path, "w") as f:
                f.write("{bukan json")

            system, note = presenter.load_system(path)

        self.assertIn("tidak dapat dimuat", note)
        self.assertEqual(len(system.registry.active), 0)


if __name__ == "__main__":
    unittest.main()

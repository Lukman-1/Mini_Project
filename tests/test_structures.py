"""Pengujian struktur data buatan sendiri: Stack, Queue, Graph (BFS/DFS/rute)."""
import math
import unittest

from structures.graph import ENTRY_NODE, EXIT_NODE, ParkingGraph, build_default_graph, zone_node
from structures.queue import Queue
from structures.stack import Stack


class TestStack(unittest.TestCase):
    def test_lifo(self):
        s = Stack()
        self.assertTrue(s.is_empty())
        self.assertIsNone(s.pop())
        self.assertIsNone(s.peek())
        for x in (1, 2, 3):
            s.push(x)
        self.assertEqual((s.peek(), len(s)), (3, 3))
        self.assertEqual([s.pop(), s.pop(), s.pop()], [3, 2, 1])
        self.assertTrue(s.is_empty())
        self.assertEqual(s.items(), [])

    def test_items_terbaru_dulu(self):
        s = Stack()
        for x in "abc":
            s.push(x)
        self.assertEqual(s.items(), ["c", "b", "a"])


class TestQueue(unittest.TestCase):
    def test_fifo_front_rear(self):
        q = Queue()
        self.assertIsNone(q.dequeue())
        self.assertIsNone(q.front())
        for x in (1, 2, 3):
            q.enqueue(x)
        self.assertEqual((q.front(), q.rear(), len(q)), (1, 3, 3))
        self.assertEqual([q.dequeue(), q.dequeue(), q.dequeue()], [1, 2, 3])
        self.assertTrue(q.is_empty())
        self.assertIsNone(q.rear())  # tail ikut di-reset saat kosong
        q.enqueue(9)
        self.assertEqual((q.front(), q.rear()), (9, 9))

    def test_insert_dan_remove(self):
        q = Queue()
        for x in (1, 2, 3):
            q.enqueue(x)
        q.insert_at(0, 0)
        q.insert_at(4, 4)  # di ujung = enqueue
        q.insert_at(2, 99)
        self.assertEqual(q.items(), [0, 1, 99, 2, 3, 4])
        self.assertEqual(q.remove_where(lambda v: v == 99), (99, 2))
        self.assertEqual(q.remove_where(lambda v: v == 4), (4, 4))  # menghapus tail
        self.assertEqual(q.rear(), 3)
        q.enqueue(5)
        self.assertEqual(q.items(), [0, 1, 2, 3, 5])
        self.assertIsNone(q.remove_where(lambda v: v == 1000))
        with self.assertRaises(IndexError):
            q.insert_at(99, 1)

    def test_remove_elemen_pertama_dan_satu_satunya(self):
        q = Queue()
        q.enqueue("x")
        self.assertEqual(q.remove_where(lambda v: v == "x"), ("x", 0))
        self.assertTrue(q.is_empty())
        self.assertIsNone(q.rear())
        q.enqueue("y")
        self.assertEqual(q.items(), ["y"])


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.g = build_default_graph(["A", "B", "C"])

    def test_rute_terpendek(self):
        route, dist = self.g.show_route(ENTRY_NODE, zone_node("C"))
        self.assertEqual((route, dist), ([ENTRY_NODE, "Zona A", "Zona B", "Zona C"], 40))
        self.assertEqual(self.g.show_route("Zona B", EXIT_NODE), (["Zona B", EXIT_NODE], 20))

    def test_rute_memilih_jalur_lebih_pendek(self):
        g = ParkingGraph()
        g.add_path("S", "T", 10)
        g.add_path("S", "M", 2)
        g.add_path("M", "T", 3)
        self.assertEqual(g.show_route("S", "T"), (["S", "M", "T"], 5))

    def test_tidak_terhubung(self):
        g = ParkingGraph()
        g.add_zone("X")
        g.add_zone("Y")
        self.assertEqual(g.show_route("X", "Y"), ([], math.inf))
        self.assertFalse(g.reachable("X", "Y"))

    def test_node_tidak_dikenal(self):
        with self.assertRaises(ValueError):
            self.g.show_route(ENTRY_NODE, "Zona Z")
        with self.assertRaises(ValueError):
            self.g.bfs("Zona Z")
        with self.assertRaises(ValueError):
            self.g.add_path("A", "B", 0)

    def test_bfs_dfs(self):
        g = ParkingGraph()
        for a, b in [("1", "2"), ("1", "3"), ("2", "4"), ("3", "4")]:
            g.add_path(a, b, 1)
        self.assertEqual(g.bfs("1"), ["1", "2", "3", "4"])
        self.assertEqual(g.dfs("1"), ["1", "2", "4", "3"])

    def test_bfs_dfs_graph_parkir(self):
        self.assertEqual(self.g.bfs(ENTRY_NODE), [ENTRY_NODE, "Zona A", "Zona B", EXIT_NODE, "Zona C"])
        self.assertEqual(sorted(self.g.dfs(ENTRY_NODE)), sorted(self.g.adjacency))
        self.assertEqual(self.g.bfs(EXIT_NODE), [EXIT_NODE])  # gerbang keluar tidak punya jalur keluar
        self.assertTrue(self.g.reachable(ENTRY_NODE, "Zona C"))
        self.assertFalse(self.g.reachable(EXIT_NODE, "Zona A"))

    def test_graph_siklus_tidak_loop_tak_hingga(self):
        g = ParkingGraph()
        g.add_path("A", "B", 1, bidirectional=True)
        g.add_path("B", "C", 1, bidirectional=True)
        g.add_path("C", "A", 1, bidirectional=True)
        self.assertEqual(len(g.bfs("A")), 3)
        self.assertEqual(len(g.dfs("A")), 3)


if __name__ == "__main__":
    unittest.main()


"""ParkingGraph: Graph berarah berbobot untuk jalur parkir.

Vertex : Gerbang Masuk, Zona A/B/C, Gerbang Keluar.
Edge   : Jalur antar-vertex beserta jarak dalam meter.

Algoritma:
- Dijkstra: mencari jarak terpendek.
- BFS: menelusuri graph menggunakan Queue.
- DFS: menelusuri graph menggunakan Stack.
"""

import math

from structures.queue import Queue
from structures.stack import Stack


ENTRY_NODE = "Gerbang Masuk"
EXIT_NODE = "Gerbang Keluar"


def zone_node(zone):
    return f"Zona {zone}"


class ParkingGraph:
    def __init__(self):
        # Dictionary: node -> daftar tetangga beserta jaraknya
        self.adjacency = {}

    def add_zone(self, name):
        """Menambahkan zona/node jika belum tersedia."""
        self.adjacency.setdefault(name, {})

    def add_path(self, src, dst, distance, bidirectional=False):
        """Menambahkan jalur antar-node."""
        if distance <= 0:
            raise ValueError("Jarak jalur harus lebih dari 0.")

        self.add_zone(src)
        self.add_zone(dst)

        self.adjacency[src][dst] = distance

        if bidirectional:
            self.adjacency[dst][src] = distance

    def _check(self, node):
        """Memastikan node tersedia di graph."""
        if node not in self.adjacency:
            raise ValueError(f"Node '{node}' tidak ada di graph.")

    # ---------- DIJKSTRA ----------

    def _dijkstra(self, start):
        """Menghitung jarak terpendek dari satu node ke semua node."""
        self._check(start)

        # Jarak awal semua node dianggap tak terhingga
        distances = {
            node: math.inf for node in self.adjacency
        }

        previous = {}
        visited = set()

        distances[start] = 0

        while True:
            current = None

            # Mencari node belum dikunjungi dengan jarak terkecil
            for node in self.adjacency:
                if node not in visited and distances[node] < math.inf:
                    if current is None or distances[node] < distances[current]:
                        current = node

            # Berhenti jika tidak ada node yang bisa dikunjungi
            if current is None:
                break

            visited.add(current)

            # Memeriksa semua tetangga dari node saat ini
            for neighbor, distance in self.adjacency[current].items():
                new_distance = distances[current] + distance

                # Memperbarui jarak jika ditemukan jalur lebih pendek
                if new_distance < distances[neighbor]:
                    distances[neighbor] = new_distance
                    previous[neighbor] = current

        return distances, previous

    def distances_from(self, start):
        """Mengembalikan jarak dari start ke semua node."""
        return self._dijkstra(start)[0]

    def show_route(self, start, end):
        """Mengembalikan rute terpendek dan total jaraknya."""
        self._check(end)

        distances, previous = self._dijkstra(start)

        if distances[end] == math.inf:
            return [], math.inf

        # Menyusun kembali jalur dari tujuan ke titik awal
        path = [end]

        while path[-1] != start:
            path.append(previous[path[-1]])

        path.reverse()

        return path, distances[end]

    # ---------- BFS DAN DFS ----------

    def bfs(self, start):
        """Breadth-First Search menggunakan Queue."""
        self._check(start)

        order = []
        visited = {start}

        queue = Queue()
        queue.enqueue(start)

        while not queue.is_empty():
            current = queue.dequeue()
            order.append(current)

            for neighbor in self.adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.enqueue(neighbor)

        return order

    def dfs(self, start):
        """Depth-First Search menggunakan Stack."""
        self._check(start)

        order = []
        visited = set()

        stack = Stack()
        stack.push(start)

        while not stack.is_empty():
            current = stack.pop()

            if current in visited:
                continue

            visited.add(current)
            order.append(current)

            # Dibalik agar urutan kunjungan mengikuti urutan tetangga
            neighbors = list(self.adjacency[current])

            for neighbor in reversed(neighbors):
                if neighbor not in visited:
                    stack.push(neighbor)

        return order

    def reachable(self, start, end):
        """Memeriksa apakah end bisa dicapai dari start."""
        return end in self.bfs(start)

    # ---------- INFORMASI GRAPH ----------

    def describe(self):
        """Menampilkan daftar jalur beserta jaraknya."""
        lines = [
            "=== JALUR ANTAR-ZONA (Adjacency List) ==="
        ]

        for node, edges in self.adjacency.items():
            if edges:
                paths = ", ".join(
                    f"{destination} ({distance} m)"
                    for destination, distance in edges.items()
                )

                lines.append(f"{node}: {paths}")
            else:
                lines.append(f"{node}: (tidak ada jalur keluar)")

        return "\n".join(lines)


def build_default_graph(zone_names):
    """Membuat graph jalur parkir secara default."""
    if not zone_names:
        raise ValueError("Minimal harus ada satu zona parkir.")

    graph = ParkingGraph()

    graph.add_zone(ENTRY_NODE)

    for zone in zone_names:
        graph.add_zone(zone_node(zone))

    graph.add_zone(EXIT_NODE)

    # Gerbang masuk menuju zona pertama
    graph.add_path(
        ENTRY_NODE,
        zone_node(zone_names[0]),
        10
    )

    # Jalur antar-zona dibuat dua arah
    for first, second in zip(zone_names, zone_names[1:]):
        graph.add_path(
            zone_node(first),
            zone_node(second),
            15,
            bidirectional=True
        )

    # Setiap zona memiliki jalur menuju gerbang keluar
    for index, zone in enumerate(zone_names):
        distance = max(10, 30 - 10 * index)

        graph.add_path(
            zone_node(zone),
            EXIT_NODE,
            distance
        )

    return graph

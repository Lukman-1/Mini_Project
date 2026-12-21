
"""Queue FIFO berbasis Singly Linked List."""

from models.node import Node


class Queue:
    """Queue umum dengan operasi FIFO."""

    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def __len__(self):
        return self._size

    def is_empty(self):
        return self._head is None

    def enqueue(self, data):
        """Menambahkan elemen ke belakang antrean."""
        node = Node(data)

        if self._tail is None:
            self._head = node
            self._tail = node
        else:
            self._tail.next = node
            self._tail = node

        self._size += 1

    def dequeue(self):
        """Mengambil elemen paling depan."""
        if self._head is None:
            return None

        node = self._head
        self._head = node.next

        if self._head is None:
            self._tail = None

        self._size -= 1
        return node.data

    def front(self):
        return self._head.data if self._head else None

    def rear(self):
        return self._tail.data if self._tail else None

    def items(self):
        """Mengambil seluruh isi antrean."""
        result = []
        node = self._head

        while node is not None:
            result.append(node.data)
            node = node.next

        return result

    def insert_at(self, index, data):
        """Menyisipkan elemen pada indeks tertentu."""
        if index < 0 or index > self._size:
            raise IndexError("Indeks di luar jangkauan antrean.")

        if index == 0:
            node = Node(data, self._head)
            self._head = node

            if self._tail is None:
                self._tail = node

        elif index == self._size:
            self.enqueue(data)
            return

        else:
            prev = self._head

            for _ in range(index - 1):
                prev = prev.next

            prev.next = Node(data, prev.next)

        self._size += 1

    def remove_where(self, predicate):
        """Menghapus elemen pertama yang memenuhi kondisi."""
        prev = None
        node = self._head
        index = 0

        while node is not None:
            if predicate(node.data):
                if prev is None:
                    self._head = node.next
                else:
                    prev.next = node.next

                if node is self._tail:
                    self._tail = prev

                self._size -= 1
                return node.data, index

            prev = node
            node = node.next
            index += 1

        return None


class WaitingQueue(Queue):
    """Antrean kendaraan yang menunggu slot parkir."""

    def dequeue_for(self, category):
        """Mengambil kendaraan FIFO sesuai kategori slot."""
        found = self.remove_where(
            lambda entry: entry.vehicle.category == category
        )
        return found[0] if found else None

    def push_front(self, entry):
        """Mengembalikan kendaraan ke posisi paling depan."""
        self.insert_at(0, entry)

    def remove_last(self):
        """Menghapus kendaraan paling belakang."""
        if self._tail is None:
            return None

        found = self.remove_where(
            lambda entry: entry is self._tail.data
        )
        return found[0] if found else None

    def remove(self, plate):
        """Menghapus kendaraan berdasarkan nomor plat."""
        return self.remove_where(
            lambda entry: entry.vehicle.plate == plate
        )

    def insert(self, index, entry):
        self.insert_at(index, entry)

    def contains(self, plate):
        return any(
            entry.vehicle.plate == plate
            for entry in self.items()
        )

    def show(self):
        """Menampilkan seluruh antrean kendaraan."""
        if self.is_empty():
            return "Antrean kosong."

        lines = ["=== ANTREAN MENUNGGU ==="]

        for i, entry in enumerate(self.items(), 1):
            lines.append(
                f"{i}. {entry.vehicle.plate} "
                f"({entry.vehicle.category}) "
                f"- tiba {entry.arrival_time:%H:%M}"
            )

        return "\n".join(lines)

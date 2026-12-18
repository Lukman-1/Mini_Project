
"""ParkingHistory: Doubly Linked List untuk riwayat masuk-keluar."""

from models.node import HistoryNode


class ParkingHistory:
    def __init__(self):
        self.head = None
        self.tail = None
        self.current = None
        self._size = 0

    def __len__(self):
        return self._size

    def append(self, record):
        """Menambahkan catatan baru di akhir."""
        node = HistoryNode(record)

        if self.tail is None:
            self.head = node
            self.tail = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node

        self.current = node
        self._size += 1

    def remove_last(self):
        """Menghapus catatan terakhir untuk proses undo."""
        if self.tail is None:
            return None

        node = self.tail
        self.tail = node.prev

        if self.tail is None:
            self.head = None
        else:
            self.tail.next = None

        self.current = self.tail
        self._size -= 1

        return node.record

    def current_record(self):
        """Mengambil catatan pada posisi sekarang."""
        return self.current.record if self.current else None

    def previous(self):
        """Berpindah ke catatan sebelumnya."""
        if self.current is None or self.current.prev is None:
            return None

        self.current = self.current.prev
        return self.current.record

    def next(self):
        """Berpindah ke catatan berikutnya."""
        if self.current is None or self.current.next is None:
            return None

        self.current = self.current.next
        return self.current.record

    def position(self):
        """Mengembalikan posisi catatan yang sedang dibuka."""
        pos = 0
        node = self.head

        while node is not None:
            pos += 1

            if node is self.current:
                return pos

            node = node.next

        return 0

    def to_list(self, reverse=False):
        """Mengambil seluruh catatan dari depan atau belakang."""
        result = []
        node = self.tail if reverse else self.head

        while node is not None:
            result.append(node.record)
            node = node.prev if reverse else node.next

        return result

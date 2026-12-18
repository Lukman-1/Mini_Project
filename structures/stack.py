
"""Stack LIFO berbasis Singly Linked List."""

from models.node import Node


class Stack:
    """Stack umum dengan operasi LIFO."""

    def __init__(self):
        self._top = None
        self._size = 0

    def __len__(self):
        return self._size

    def is_empty(self):
        return self._top is None

    def push(self, data):
        """Menambahkan elemen ke bagian atas Stack."""
        self._top = Node(data, self._top)
        self._size += 1

    def pop(self):
        """Mengambil dan menghapus elemen teratas."""
        if self._top is None:
            return None

        node = self._top
        self._top = node.next
        self._size -= 1

        return node.data

    def peek(self):
        """Melihat elemen teratas tanpa menghapusnya."""
        return self._top.data if self._top else None

    def items(self):
        """Mengambil isi Stack dari terbaru ke terlama."""
        result = []
        node = self._top

        while node is not None:
            result.append(node.data)
            node = node.next

        return result


class AuditStack(Stack):
    """Stack untuk menyimpan aksi terakhir dan mendukung Undo."""


"""Node dasar untuk struktur data yang diimplementasikan sendiri."""


class Node:
    """Node untuk Singly Linked List, Stack, dan Queue."""

    def __init__(self, data, next_node=None):
        self.data = data
        self.next = next_node


class HistoryNode:
    """Node untuk Doubly Linked List pada riwayat parkir."""

    def __init__(self, record):
        self.record = record
        self.prev = None
        self.next = None

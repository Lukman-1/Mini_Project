
"""ParkingLot: Mengelola slot dan zona parkir menggunakan Array List."""

from models.data_model import CATEGORIES, Slot


# Zona -> (kategori kendaraan, jumlah slot)
DEFAULT_LAYOUT = {
    "A": ("mobil", 5),
    "B": ("motor", 5),
    "C": ("mobil", 4),
}


class ParkingLot:
    def __init__(self, layout=None):
        layout = layout or DEFAULT_LAYOUT

        self.slots = []       # Array List untuk menyimpan seluruh slot
        self._index = {}      # Dictionary untuk pencarian slot berdasarkan ID
        self.zone_names = list(layout)

        # Membuat slot berdasarkan konfigurasi zona
        for zone, (category, count) in layout.items():

            if category not in CATEGORIES:
                raise ValueError(
                    f"Kategori zona {zone} tidak valid: {category}"
                )

            for number in range(1, count + 1):
                slot_id = f"{zone}{number:02d}"
                slot = Slot(slot_id, zone, category)

                self.slots.append(slot)
                self._index[slot_id] = slot

    def get_slot(self, slot_id):
        """Mengambil slot berdasarkan ID."""
        if slot_id not in self._index:
            raise ValueError(f"Slot {slot_id} tidak ditemukan.")

        return self._index[slot_id]

    def slots_in_zone(self, zone):
        """Mengambil seluruh slot dalam zona tertentu."""
        return [
            slot for slot in self.slots
            if slot.zone == zone
        ]

    def find_available_slot(self, category, zone_order=None):
        """Mencari slot kosong berdasarkan kategori dan prioritas zona."""
        order = zone_order or self.zone_names

        # Menentukan prioritas setiap zona
        rank = {
            zone: index
            for index, zone in enumerate(order)
        }

        # Mengambil slot kosong dengan kategori yang sesuai
        candidates = [
            slot for slot in self.slots
            if slot.is_free and slot.category == category
        ]

        if not candidates:
            return None

        # Memilih zona prioritas, kemudian nomor slot terkecil
        return min(
            candidates,
            key=lambda slot: (
                rank.get(slot.zone, len(rank)),
                slot.slot_id
            )
        )

    def occupy(self, slot_id, plate):
        """Mengisi slot dengan kendaraan."""
        slot = self.get_slot(slot_id)

        if not slot.is_free:
            raise ValueError(
                f"Slot {slot_id} sudah terisi oleh {slot.plate}."
            )

        slot.plate = plate
        return slot

    def release(self, slot_id):
        """Mengosongkan slot parkir."""
        slot = self.get_slot(slot_id)

        if slot.is_free:
            raise ValueError(f"Slot {slot_id} sudah kosong.")

        slot.plate = None
        return slot

    def counts(self):
        """Mengembalikan jumlah total, terisi, dan kosong."""
        total = len(self.slots)

        occupied = sum(
            1 for slot in self.slots
            if not slot.is_free
        )

        free = total - occupied

        return total, occupied, free

    def show_slots(self):
        """Menampilkan denah seluruh area parkir."""
        lines = ["=== DENAH AREA PARKIR ==="]

        for zone in self.zone_names:
            zone_slots = self.slots_in_zone(zone)

            occupied = sum(
                1 for slot in zone_slots
                if not slot.is_free
            )

            category = (
                zone_slots[0].category
                if zone_slots else "-"
            )

            lines.append(
                f"Zona {zone} ({category}) - "
                f"terisi {occupied}/{len(zone_slots)}"
            )

            cells = [
                f"[{slot.slot_id}: {slot.plate or 'kosong'}]"
                for slot in zone_slots
            ]

            lines.append("  " + " ".join(cells))

        total, occupied, free = self.counts()

        lines.append(
            f"Total: {total} slot | "
            f"terisi {occupied} | kosong {free}"
        )

        return "\n".join(lines)

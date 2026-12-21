
"""VehicleRegistry: Mengelola data kendaraan yang sedang parkir."""

class VehicleRegistry:
    def __init__(self):
        # Dictionary untuk menyimpan detail kendaraan aktif
        self.active = {}

        # Set untuk mencatat plat nomor kendaraan yang sedang aktif
        self.active_plates = set()

    def is_active(self, plate):
        """Memeriksa apakah kendaraan sedang berada di area parkir."""
        return plate in self.active_plates

    def get(self, plate):
        """Mengambil data kendaraan berdasarkan plat nomor."""
        return self.active.get(plate)

    def register_entry(self, vehicle, slot_id, entry_time):
        """Mencatat kendaraan yang masuk ke area parkir."""

        plate = vehicle.plate

        if plate in self.active_plates:
            raise ValueError(
                f"Kendaraan {plate} sudah tercatat aktif di area parkir."
            )

        record = {
            "vehicle": vehicle,
            "slot_id": slot_id,
            "entry_time": entry_time
        }

        self.active[plate] = record
        self.active_plates.add(plate)

        return record

    def register_exit(self, plate):
        """Menghapus catatan kendaraan yang keluar dari area parkir."""

        if plate not in self.active_plates:
            raise ValueError(
                f"Kendaraan {plate} tidak memiliki catatan masuk aktif."
            )

        self.active_plates.discard(plate)

        return self.active.pop(plate)

    def restore(self, record):
        """Mengembalikan catatan kendaraan untuk kebutuhan Undo."""

        plate = record["vehicle"].plate

        if plate in self.active_plates:
            raise ValueError(
                f"Kendaraan {plate} sudah aktif."
            )

        self.active[plate] = record
        self.active_plates.add(plate)

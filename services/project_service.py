
"""ParkingService: Integrasi seluruh proses sistem parkir."""

import math
from datetime import datetime

from models.data_model import (
    CATEGORIES,
    TARIF_PER_JAM,
    Vehicle,
    WaitingEntry,
    normalize_plate,
    rupiah
)

from structures.stack import AuditStack
from structures.graph import ENTRY_NODE, EXIT_NODE, build_default_graph, zone_node
from structures.linked_list import ParkingHistory
from structures.queue import WaitingQueue

from services.parking_lot import ParkingLot
from services.vehicle_registry import VehicleRegistry


class ParkingService:
    def __init__(self, layout=None):
        # Menghubungkan seluruh komponen sistem
        self.lot = ParkingLot(layout)
        self.registry = VehicleRegistry()
        self.queue = WaitingQueue()
        self.history = ParkingHistory()
        self.audit = AuditStack()
        self.graph = build_default_graph(self.lot.zone_names)

    # ---------- HELPER ----------

    def _zone_order(self):
        """Menentukan prioritas zona berdasarkan jarak dari gerbang masuk."""
        distances = self.graph.distances_from(ENTRY_NODE)

        return sorted(
            self.lot.zone_names,
            key=lambda zone: (
                distances.get(zone_node(zone), math.inf),
                zone
            )
        )

    @staticmethod
    def calculate_fee(category, entry_time, exit_time):
        """Menghitung lama parkir dan biaya."""
        seconds = (exit_time - entry_time).total_seconds()

        if seconds < 0:
            raise ValueError(
                "Waktu keluar tidak boleh lebih awal dari waktu masuk."
            )

        hours = max(1, math.ceil(seconds / 3600))
        fee = hours * TARIF_PER_JAM[category]

        return hours, fee

    def _park(self, vehicle, slot, now, queue_entry=None):
        """Memproses kendaraan yang mendapatkan slot parkir."""
        self.registry.register_entry(
            vehicle,
            slot.slot_id,
            now
        )

        self.lot.occupy(
            slot.slot_id,
            vehicle.plate
        )

        self.history.append({
            "type": "MASUK",
            "plate": vehicle.plate,
            "category": vehicle.category,
            "slot": slot.slot_id,
            "time": now
        })

        self.audit.push({
            "type": "ENTRY",
            "plate": vehicle.plate,
            "slot_id": slot.slot_id,
            "queue_entry": queue_entry
        })

    def _parked_result(self, vehicle, slot):
        """Menyiapkan informasi kendaraan yang berhasil parkir."""
        route, distance = self.graph.show_route(
            ENTRY_NODE,
            zone_node(slot.zone)
        )

        return {
            "status": "parked",
            "plate": vehicle.plate,
            "slot": slot.slot_id,
            "zone": slot.zone,
            "route": route,
            "distance": distance
        }

    def _process_queue(self, now):
        """Mengisi slot kosong berdasarkan antrean FIFO per kategori."""
        promoted = []

        for category in CATEGORIES:
            while True:
                slot = self.lot.find_available_slot(
                    category,
                    self._zone_order()
                )

                if slot is None:
                    break

                entry = self.queue.dequeue_for(category)

                if entry is None:
                    break

                self._park(
                    entry.vehicle,
                    slot,
                    now,
                    queue_entry=entry
                )

                result = self._parked_result(
                    entry.vehicle,
                    slot
                )

                promoted.append(result)

        return promoted

    # ---------- KENDARAAN MASUK ----------

    def arrive(self, plate, category, now=None):
        """Memproses kendaraan yang masuk ke area parkir."""
        now = now or datetime.now()

        vehicle = Vehicle(
            normalize_plate(plate),
            category
        )

        if self.registry.is_active(vehicle.plate):
            raise ValueError(
                f"Kendaraan {vehicle.plate} masih tercatat aktif di area parkir."
            )

        if self.queue.contains(vehicle.plate):
            raise ValueError(
                f"Kendaraan {vehicle.plate} sudah berada dalam antrean."
            )

        slot = self.lot.find_available_slot(
            vehicle.category,
            self._zone_order()
        )

        # Jika tidak ada slot, kendaraan masuk antrean
        if slot is None:
            self.queue.enqueue(
                WaitingEntry(vehicle, now)
            )

            self.audit.push({
                "type": "QUEUE",
                "plate": vehicle.plate
            })

            return {
                "status": "queued",
                "plate": vehicle.plate,
                "position": len(self.queue)
            }

        self._park(vehicle, slot, now)

        return self._parked_result(vehicle, slot)

    # ---------- KENDARAAN KELUAR ----------

    def depart(self, plate, now=None):
        """Memproses kendaraan yang keluar dari area parkir."""
        now = now or datetime.now()
        plate = normalize_plate(plate)

        record = self.registry.get(plate)

        if record is None:
            raise ValueError(
                f"Kendaraan {plate} tidak memiliki catatan masuk aktif."
            )

        category = record["vehicle"].category

        hours, fee = self.calculate_fee(
            category,
            record["entry_time"],
            now
        )

        # Menghapus kendaraan dari sistem parkir
        self.registry.register_exit(plate)

        slot = self.lot.release(record["slot_id"])

        self.history.append({
            "type": "KELUAR",
            "plate": plate,
            "category": category,
            "slot": slot.slot_id,
            "time": now,
            "hours": hours,
            "fee": fee
        })

        self.audit.push({
            "type": "EXIT",
            "record": record,
            "slot_id": slot.slot_id
        })

        # Menentukan rute menuju gerbang keluar
        route, distance = self.graph.show_route(
            zone_node(slot.zone),
            EXIT_NODE
        )

        # Mengisi slot kosong dari kendaraan yang sedang antre
        promoted = self._process_queue(now)

        return {
            "plate": plate,
            "slot": slot.slot_id,
            "entry_time": record["entry_time"],
            "exit_time": now,
            "hours": hours,
            "fee": fee,
            "route": route,
            "distance": distance,
            "promoted": promoted
        }

    # ---------- ANTREAN ----------

    def cancel_waiting(self, plate):
        """Membatalkan kendaraan yang sedang menunggu antrean."""
        plate = normalize_plate(plate)

        removed = self.queue.remove(plate)

        if removed is None:
            raise ValueError(
                f"Kendaraan {plate} tidak ada dalam antrean."
            )

        entry, index = removed

        self.audit.push({
            "type": "QUEUE_CANCEL",
            "entry": entry,
            "index": index
        })

        return {
            "plate": plate,
            "index": index + 1
        }

    # ---------- PENCARIAN KENDARAAN ----------

    def find_vehicle(self, plate, now=None):
        """Mencari kendaraan berdasarkan plat nomor."""
        now = now or datetime.now()
        plate = normalize_plate(plate)

        record = self.registry.get(plate)

        # Kendaraan sedang parkir
        if record is not None:
            slot = self.lot.get_slot(record["slot_id"])
            category = record["vehicle"].category

            hours, fee = self.calculate_fee(
                category,
                record["entry_time"],
                max(now, record["entry_time"])
            )

            return {
                "status": "parked",
                "plate": plate,
                "category": category,
                "slot": slot.slot_id,
                "zone": slot.zone,
                "entry_time": record["entry_time"],
                "hours": hours,
                "estimated_fee": fee
            }

        # Kendaraan masih dalam antrean
        for index, entry in enumerate(self.queue.items(), 1):
            if entry.vehicle.plate == plate:
                return {
                    "status": "queued",
                    "plate": plate,
                    "category": entry.vehicle.category,
                    "position": index,
                    "arrival_time": entry.arrival_time
                }

        return {
            "status": "none",
            "plate": plate
        }

    # ---------- STATISTIK ZONA ----------

    def zone_stats(self):
        """Menghitung statistik penggunaan setiap zona."""
        stats = []

        for zone in self.lot.zone_names:
            slots = self.lot.slots_in_zone(zone)

            used = sum(
                1 for slot in slots
                if not slot.is_free
            )

            total = len(slots)
            free = total - used

            percent = (
                round(100 * used / total)
                if total else 0
            )

            stats.append({
                "zone": zone,
                "category": slots[0].category,
                "total": total,
                "used": used,
                "free": free,
                "percent": percent
            })

        return stats

    # ---------- UNDO ----------

    def undo(self):
        """Membatalkan aksi terakhir menggunakan AuditStack."""
        action = self.audit.pop()

        if action is None:
            raise ValueError(
                "Tidak ada aksi yang dapat dibatalkan."
            )

        kind = action["type"]

        # Membatalkan kendaraan yang baru masuk antrean
        if kind == "QUEUE":
            self.queue.remove_last()

            return {
                "type": kind,
                "message": f"Antrean {action['plate']} dibatalkan."
            }

        # Mengembalikan kendaraan yang dibatalkan dari antrean
        if kind == "QUEUE_CANCEL":
            entry = action["entry"]
            index = action["index"]

            self.queue.insert(index, entry)

            return {
                "type": kind,
                "message": (
                    f"{entry.vehicle.plate} dikembalikan "
                    f"ke antrean posisi {index + 1}."
                )
            }

        # Membatalkan kendaraan yang masuk ke slot
        if kind == "ENTRY":
            self.registry.register_exit(action["plate"])

            self.lot.release(action["slot_id"])
            self.history.remove_last()

            queue_entry = action["queue_entry"]

            if queue_entry is not None:
                self.queue.push_front(queue_entry)

                message = (
                    f"Masuk {action['plate']} ke {action['slot_id']} "
                    "dibatalkan; kendaraan kembali ke depan antrean."
                )
            else:
                message = (
                    f"Masuk {action['plate']} ke "
                    f"{action['slot_id']} dibatalkan."
                )

            return {
                "type": kind,
                "message": message
            }

        # Membatalkan kendaraan yang keluar
        if kind == "EXIT":
            record = action["record"]

            self.history.remove_last()

            self.lot.occupy(
                action["slot_id"],
                record["vehicle"].plate
            )

            self.registry.restore(record)

            return {
                "type": kind,
                "message": (
                    f"Keluar {record['vehicle'].plate} dibatalkan; "
                    f"slot {action['slot_id']} terisi kembali."
                )
            }

        raise ValueError(
            f"Jenis aksi tidak dikenal: {kind}"
        )

    # ---------- KONSISTENSI DATA ----------

    def is_consistent(self):
        """Memeriksa kesesuaian data slot, kendaraan, dan antrean."""
        total, occupied, free = self.lot.counts()

        if occupied + free != total:
            return False

        lot_plates = {
            slot.plate
            for slot in self.lot.slots
            if not slot.is_free
        }

        # Memastikan satu plat tidak menempati dua slot
        if len(lot_plates) != occupied:
            return False

        if set(self.registry.active) != self.registry.active_plates:
            return False

        if lot_plates != self.registry.active_plates:
            return False

        for plate, record in self.registry.active.items():
            slot = self.lot.get_slot(record["slot_id"])

            if slot.plate != plate:
                return False

        queued = [
            entry.vehicle.plate
            for entry in self.queue.items()
        ]

        if len(queued) != len(set(queued)):
            return False

        if set(queued) & self.registry.active_plates:
            return False

        return True

    # ---------- LAPORAN ----------

    def report(self):
        """Membuat laporan kondisi dan aktivitas parkir."""
        total, occupied, free = self.lot.counts()
        records = self.history.to_list()

        masuk = sum(
            1 for record in records
            if record["type"] == "MASUK"
        )

        keluar = sum(
            1 for record in records
            if record["type"] == "KELUAR"
        )

        pendapatan = sum(
            record["fee"]
            for record in records
            if record["type"] == "KELUAR"
        )

        lines = [
            "=== LAPORAN PARKIR ===",
            f"Total slot       : {total}",
            f"Slot terisi      : {occupied}",
            f"Slot kosong      : {free}",
            f"Kendaraan antre  : {len(self.queue)}",
            f"Total masuk      : {masuk}",
            f"Total keluar     : {keluar}",
            f"Pendapatan       : {rupiah(pendapatan)}"
        ]

        # Menampilkan penggunaan setiap zona
        for stat in self.zone_stats():
            filled = stat["percent"] // 10

            bar = (
                "#" * filled
                + "." * (10 - filled)
            )

            lines.append(
                f"  Zona {stat['zone']} ({stat['category']}): "
                f"{stat['used']}/{stat['total']} terisi "
                f"[{bar}] {stat['percent']}%"
            )

        lines.append(
            f"Aksi tercatat di audit stack: {len(self.audit)}"
        )

        consistency = (
            "OK" if self.is_consistent()
            else "TIDAK KONSISTEN"
        )

        lines.append(
            f"Konsistensi data : {consistency}"
        )

        return "\n".join(lines)

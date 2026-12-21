
"""Storage: Menyimpan dan memuat data parkir menggunakan JSON."""

import csv
import json
import os
from datetime import datetime

from models.data_model import Vehicle, WaitingEntry


FORMAT_VERSION = 1


def _dt(value):
    """Mengubah datetime menjadi teks ISO."""
    return value.isoformat(timespec="seconds")


def snapshot(service):
    """Mengambil kondisi kendaraan aktif, antrean, dan riwayat."""

    active_data = []

    for record in service.registry.active.values():
        active_data.append({
            "plate": record["vehicle"].plate,
            "category": record["vehicle"].category,
            "slot": record["slot_id"],
            "entry_time": _dt(record["entry_time"])
        })

    queue_data = []

    for entry in service.queue.items():
        queue_data.append({
            "plate": entry.vehicle.plate,
            "category": entry.vehicle.category,
            "arrival_time": _dt(entry.arrival_time)
        })

    history_data = [
        {
            **record,
            "time": _dt(record["time"])
        }
        for record in service.history.to_list()
    ]

    return {
        "version": FORMAT_VERSION,
        "active": active_data,
        "queue": queue_data,
        "history": history_data
    }


def save_json(service, path):
    """Menyimpan kondisi sistem parkir ke file JSON."""

    folder = os.path.dirname(path)

    if folder:
        os.makedirs(folder, exist_ok=True)

    # Menggunakan file sementara sebelum mengganti file utama
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(
            snapshot(service),
            file,
            indent=2,
            ensure_ascii=False
        )

    # Mengganti file utama secara atomik
    os.replace(temp_path, path)


def load_json(service, path):
    """Memuat data JSON ke sistem parkir yang masih kosong."""

    if not os.path.exists(path):
        return False

    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    # Memeriksa versi format data
    if data.get("version") != FORMAT_VERSION:
        raise ValueError("Versi format file data tidak dikenal.")

    # Memastikan sistem belum memiliki data
    if (
        service.registry.active
        or len(service.queue)
        or len(service.history)
    ):
        raise ValueError("Data hanya bisa dimuat ke sistem yang masih kosong.")

    # Memulihkan kendaraan yang masih aktif
    for item in data["active"]:
        vehicle = Vehicle(
            item["plate"],
            item["category"]
        )

        slot = service.lot.get_slot(item["slot"])

        service.lot.occupy(
            slot.slot_id,
            vehicle.plate
        )

        entry_time = datetime.fromisoformat(item["entry_time"])

        service.registry.register_entry(
            vehicle,
            slot.slot_id,
            entry_time
        )

    # Memulihkan antrean kendaraan
    for item in data["queue"]:
        vehicle = Vehicle(
            item["plate"],
            item["category"]
        )

        arrival_time = datetime.fromisoformat(item["arrival_time"])

        entry = WaitingEntry(
            vehicle,
            arrival_time
        )

        service.queue.enqueue(entry)

    # Memulihkan riwayat parkir
    for record in data["history"]:
        history_record = dict(record)

        history_record["time"] = datetime.fromisoformat(
            history_record["time"]
        )

        service.history.append(history_record)

    # Memeriksa konsistensi data setelah pemulihan
    if not service.is_consistent():
        raise ValueError("Data yang dimuat tidak konsisten.")

    return True


def export_history_csv(service, path):
    """Mengekspor seluruh riwayat parkir ke file CSV."""

    folder = os.path.dirname(path)

    if folder:
        os.makedirs(folder, exist_ok=True)

    records = service.history.to_list()

    with open(
        path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "waktu",
            "jenis",
            "plat",
            "kategori",
            "slot",
            "lama_jam",
            "biaya"
        ])

        for record in records:
            writer.writerow([
                record["time"].strftime("%Y-%m-%d %H:%M"),
                record["type"],
                record["plate"],
                record["category"],
                record["slot"],
                record.get("hours", ""),
                record.get("fee", "")
            ])

    return len(records)

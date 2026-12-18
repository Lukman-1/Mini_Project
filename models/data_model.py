
from datetime import datetime

CATEGORIES = ("mobil", "motor")

TARIF_PER_JAM = {
    "mobil": 5000,
    "motor": 2000
}


def normalize_plate(plate):
    cleaned = "".join(str(plate).split()).upper()

    if not cleaned:
        raise ValueError("Nomor plat tidak boleh kosong.")

    if not cleaned.isalnum():
        raise ValueError("Nomor plat hanya boleh berisi huruf dan angka.")

    return cleaned


def rupiah(amount):
    return "Rp" + f"{amount:,}".replace(",", ".")


class Vehicle:
    def __init__(self, plate, category):
        self.plate = plate
        self.category = category


class Slot:
    def __init__(self, slot_id, zone, category, plate=None):
        self.slot_id = slot_id
        self.zone = zone
        self.category = category
        self.plate = plate

    @property
    def is_free(self):
        return self.plate is None


class WaitingEntry:
    def __init__(self, vehicle, arrival_time):
        self.vehicle = vehicle
        self.arrival_time = arrival_time

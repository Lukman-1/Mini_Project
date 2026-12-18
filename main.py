
"""Smart Parking Lot Simulator - antarmuka CLI untuk petugas parkir."""

import os
from datetime import datetime, timedelta

from models.data_model import normalize_plate, rupiah
from services import storage
from services.project_service import ParkingService
from structures.graph import ENTRY_NODE, EXIT_NODE, zone_node


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "parking_data.json")


class Batal(Exception):
    """Operator memilih kembali ke menu utama saat mengisi input."""


def ask(prompt, zero_cancels=True):
    text = input(prompt).strip()

    if text.lower() == "batal" or (zero_cancels and text == "0"):
        raise Batal

    return text


HINT = "(ketik 0 atau 'batal' untuk kembali ke menu)"


def format_record(r):
    t = r["time"].strftime("%d-%m-%Y %H:%M")

    if r["type"] == "MASUK":
        return f"[{t}] MASUK  {r['plate']} ({r['category']}) -> slot {r['slot']}"

    return (
        f"[{t}] KELUAR {r['plate']} ({r['category']}) <- slot {r['slot']} "
        f"| {r['hours']} jam | {rupiah(r['fee'])}"
    )


def print_arrival(res):
    if res["status"] == "parked":
        print(f"-> {res['plate']} menempati slot {res['slot']} (Zona {res['zone']}).")
        print(f"   Rute: {' -> '.join(res['route'])} ({res['distance']} m)")
    else:
        print(f"-> Slot untuk {res['plate']} penuh. Masuk antrean posisi {res['position']}.")


def print_departure(res):
    print(
        f"-> {res['plate']} keluar dari slot {res['slot']}. "
        f"Lama parkir {res['hours']} jam, biaya {rupiah(res['fee'])}."
    )

    print(f"   Rute keluar: {' -> '.join(res['route'])} ({res['distance']} m)")

    for p in res["promoted"]:
        print(f"   Dari antrean: {p['plate']} kini menempati slot {p['slot']}.")


# ==================================================
# MENU KENDARAAN
# ==================================================

def menu_masuk(system):
    print(HINT)

    plate = ask("Plat nomor            : ")
    category = ask("Kategori (mobil/motor): ")

    print_arrival(system.arrive(plate, category))


def menu_keluar(system):
    print(HINT)

    plate = ask("Plat nomor : ")
    hours_text = ask(
        "Lama parkir simulasi (jam, Enter = waktu nyata): ",
        zero_cancels=False
    )

    now = None

    if hours_text:
        try:
            hours = float(hours_text.replace(",", "."))
        except ValueError:
            raise ValueError("Lama parkir harus berupa angka, contoh: 2 atau 2.5")

        record = system.registry.get(normalize_plate(plate))

        if record is not None:
            now = record["entry_time"] + timedelta(hours=hours)

    print_departure(system.depart(plate, now))


def menu_antrean(system):
    print(system.queue.show())


# ==================================================
# MENU RIWAYAT DAN LAPORAN
# ==================================================

def menu_riwayat(system):
    print("\n========== RIWAYAT MASUK-KELUAR & LAPORAN ==========")

    print("\n--- LAPORAN PARKIR ---")
    print(system.report())

    history = system.history

    if history.current_record() is None:
        print("\nRiwayat masih kosong.")
        return

    print("\n--- NAVIGASI RIWAYAT ---")

    while True:
        print(
            f"\nCatatan {history.position()}/{len(history)}: "
            f"{format_record(history.current_record())}"
        )

        cmd = input(
            "[p] sebelumnya  [n] berikutnya  [l] semua  [q] kembali : "
        ).strip().lower()

        if cmd == "p":
            if history.previous() is None:
                print("Sudah di catatan paling awal.")

        elif cmd == "n":
            if history.next() is None:
                print("Sudah di catatan paling akhir.")

        elif cmd == "l":
            for record in history.to_list():
                print("  " + format_record(record))

        elif cmd == "q":
            return

        else:
            print("Pilihan tidak valid.")


# ==================================================
# MENU GRAPH: DIJKSTRA, BFS, DAN DFS
# ==================================================

def _resolve_node(system, text):
    text = text.strip().lower()

    if text in ("", "masuk"):
        return ENTRY_NODE

    if text == "keluar":
        return EXIT_NODE

    node = zone_node(text.upper())

    if node not in system.graph.adjacency:
        raise ValueError(
            "Node tidak dikenal. Gunakan 'masuk', 'keluar', atau huruf zona."
        )

    return node


def menu_rute(system):
    print(system.graph.describe())
    print(HINT)

    start = _resolve_node(
        system,
        ask("Asal (masuk/keluar/huruf zona, Enter = masuk): ", False)
    )

    end = _resolve_node(
        system,
        ask("Tujuan (masuk/keluar/huruf zona)             : ", False)
    )

    route, distance = system.graph.show_route(start, end)

    if not route:
        print("Tidak ada rute dari asal ke tujuan.")
    else:
        print(f"Rute: {' -> '.join(route)} ({distance} m)")


def menu_keterhubungan(system):
    print(system.graph.describe())

    start = _resolve_node(
        system,
        ask("Mulai dari (masuk/keluar/huruf zona, Enter = masuk): ", False)
    )

    bfs_result = system.graph.bfs(start)
    dfs_result = system.graph.dfs(start)

    print("BFS (melebar) : " + " -> ".join(bfs_result))
    print("DFS (mendalam): " + " -> ".join(dfs_result))

    unreachable = [
        node
        for node in system.graph.adjacency
        if node not in bfs_result
    ]

    if not unreachable:
        print("Semua area dapat dijangkau.")
    else:
        print("Tidak terjangkau dari titik ini: " + ", ".join(unreachable))


def menu_jalur(system):
    while True:
        print("""
===== JALUR / RUTE ANTAR-ZONA =====
1. Dijkstra (rute terpendek)
2. BFS / DFS (penelusuran area)
0. Kembali
""")

        choice = input("Pilih submenu: ").strip()

        if choice == "1":
            menu_rute(system)

        elif choice == "2":
            menu_keterhubungan(system)

        elif choice == "0":
            return

        else:
            print("Pilihan tidak valid.")

        input("\nTekan Enter untuk kembali ke submenu...")


# ==================================================
# MENU FITUR LAINNYA
# ==================================================

def menu_undo(system):
    print("-> " + system.undo()["message"])


def menu_cari(system):
    print(HINT)

    info = system.find_vehicle(ask("Plat nomor : "))

    if info["status"] == "parked":
        print(
            f"{info['plate']} ({info['category']}) sedang parkir "
            f"di slot {info['slot']} (Zona {info['zone']})."
        )

        print(
            f"Masuk {info['entry_time']:%d-%m-%Y %H:%M}. "
            f"Jika keluar sekarang: {info['hours']} jam, "
            f"{rupiah(info['estimated_fee'])}."
        )

    elif info["status"] == "queued":
        print(
            f"{info['plate']} ({info['category']}) menunggu "
            f"di antrean posisi {info['position']} "
            f"sejak {info['arrival_time']:%H:%M}."
        )

    else:
        print(
            f"Kendaraan {info['plate']} tidak ditemukan "
            "di area parkir maupun antrean."
        )


def menu_batal_antre(system):
    print(HINT)

    res = system.cancel_waiting(ask("Plat nomor di antrean : "))

    print(
        f"-> {res['plate']} "
        f"(posisi {res['index']}) dikeluarkan dari antrean."
    )


# ==================================================
# DEMO SKENARIO
# ==================================================

def run_demo():
    print("##### DEMO SKENARIO (tidak mengubah data tersimpan) #####")

    system = ParkingService()
    t0 = datetime(2026, 11, 16, 8, 0)

    for i in range(1, 11):
        plate = f"B100{i}XY" if i < 10 else "B2000XY"
        print_arrival(
            system.arrive(plate, "mobil", t0 + timedelta(minutes=i))
        )

    print_arrival(
        system.arrive("D5555AB", "motor", t0 + timedelta(minutes=11))
    )

    print("\n" + system.lot.show_slots())
    print("\n" + system.queue.show())

    print("\n>> B1001XY keluar setelah 2,5 jam:")

    print_departure(
        system.depart(
            "B1001XY",
            t0 + timedelta(hours=2, minutes=31)
        )
    )

    print("\n" + system.lot.show_slots())

    print("\n>> Undo (membatalkan masuknya kendaraan dari antrean):")
    print("-> " + system.undo()["message"])

    print(system.queue.show())
    print("\n" + system.report())


# ==================================================
# MENU UTAMA
# ==================================================

MENU = """
===== SMART PARKING LOT SIMULATOR =====
 1. Tampilkan denah & status slot
 2. Kendaraan masuk
 3. Kendaraan keluar
 4. Tampilkan antrean
 5. Riwayat masuk-keluar & laporan
 6. Jalur / rute antar-zona
 7. Undo aksi terakhir
 8. Cari kendaraan (plat)
 9. Batalkan kendaraan dari antrean
10. Jalankan demo skenario
 0. Simpan & keluar
"""


ACTIONS = {
    "1": (lambda s: print(s.lot.show_slots()), False, True),
    "2": (menu_masuk, True, True),
    "3": (menu_keluar, True, True),
    "4": (menu_antrean, False, True),
    "5": (menu_riwayat, False, False),
    "6": (menu_jalur, False, False),
    "7": (menu_undo, True, True),
    "8": (menu_cari, False, True),
    "9": (menu_batal_antre, True, True),
    "10": (lambda s: run_demo(), False, True),
}


# ==================================================
# PENYIMPANAN DAN PROGRAM UTAMA
# ==================================================

def _autosave(system, data_file):
    try:
        storage.save_json(system, data_file)
    except OSError as err:
        print(f"(Peringatan: data gagal disimpan: {err})")


def main(data_file=DATA_FILE, pause=True):
    system = ParkingService()

    try:
        if storage.load_json(system, data_file):
            print(
                f"Data sebelumnya dimuat: "
                f"{len(system.registry.active)} kendaraan parkir, "
                f"{len(system.queue)} antre, "
                f"{len(system.history)} catatan riwayat."
            )

    except (ValueError, KeyError, OSError) as err:
        print(
            f"(Data tersimpan tidak dapat dimuat: {err}. "
            "Memulai dari kosong.)"
        )
        system = ParkingService()

    while True:
        print(MENU)

        try:
            choice = input("Pilih menu: ").strip()

            if choice == "0":
                _autosave(system, data_file)
                print("Data tersimpan. Sampai jumpa.")
                break

            if choice not in ACTIONS:
                print("Pilihan tidak valid. Ketik angka menu lalu tekan Enter.")
                continue

            action, mutates, wait = ACTIONS[choice]

            print()

            try:
                action(system)

                if mutates:
                    _autosave(system, data_file)

            except Batal:
                print("Dibatalkan. Kembali ke menu.")

            except ValueError as err:
                print(f"Gagal: {err}")

            if pause and wait:
                input("\nTekan Enter untuk kembali ke menu...")

        except (EOFError, KeyboardInterrupt):
            print("\nKeluar.")
            _autosave(system, data_file)
            break


if __name__ == "__main__":
    main()

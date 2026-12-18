"""Presenter: fungsi bantu tampilan (tanpa Tkinter) yang dipakai antarmuka GUI.

Dipisah dari gui.py supaya mudah diuji tanpa membuka jendela.
"""

from datetime import timedelta

from models.data_model import normalize_plate, rupiah
from services import storage
from services.project_service import ParkingService


def parse_hours(text):
    """Mengubah teks lama parkir simulasi menjadi angka jam.

    Teks kosong berarti memakai waktu nyata (mengembalikan None).
    """
    text = text.strip()

    if not text:
        return None

    try:
        hours = float(text.replace(",", "."))
    except ValueError:
        raise ValueError("Lama parkir harus berupa angka, contoh: 2 atau 2.5")

    if hours < 0:
        raise ValueError("Lama parkir tidak boleh negatif.")

    return hours


def departure_time(system, plate, hours_text):
    """Menentukan waktu keluar simulasi; None berarti waktu nyata."""
    hours = parse_hours(hours_text)

    if hours is None:
        return None

    record = system.registry.get(normalize_plate(plate))

    if record is None:
        # Biarkan ParkingService.depart yang melaporkan kesalahannya.
        return None

    return record["entry_time"] + timedelta(hours=hours)


def describe_arrival(res):
    if res["status"] == "parked":
        return (
            f"{res['plate']} menempati slot {res['slot']} (Zona {res['zone']}).\n"
            f"   Rute: {' -> '.join(res['route'])} ({res['distance']} m)"
        )

    return (
        f"Slot untuk {res['plate']} penuh. "
        f"Masuk antrean posisi {res['position']}."
    )


def describe_departure(res):
    lines = [
        f"{res['plate']} keluar dari slot {res['slot']}. "
        f"Lama parkir {res['hours']} jam, biaya {rupiah(res['fee'])}.",
        f"   Rute keluar: {' -> '.join(res['route'])} ({res['distance']} m)",
    ]

    for p in res["promoted"]:
        lines.append(
            f"   Dari antrean: {p['plate']} kini menempati slot {p['slot']}."
        )

    return "\n".join(lines)


def describe_find(info):
    if info["status"] == "parked":
        return (
            f"{info['plate']} ({info['category']}) sedang parkir "
            f"di slot {info['slot']} (Zona {info['zone']}).\n"
            f"   Masuk {info['entry_time']:%d-%m-%Y %H:%M}. "
            f"Jika keluar sekarang: {info['hours']} jam, "
            f"{rupiah(info['estimated_fee'])}."
        )

    if info["status"] == "queued":
        return (
            f"{info['plate']} ({info['category']}) menunggu "
            f"di antrean posisi {info['position']} "
            f"sejak {info['arrival_time']:%H:%M}."
        )

    return (
        f"Kendaraan {info['plate']} tidak ditemukan "
        "di area parkir maupun antrean."
    )


def describe_route(graph, start, end):
    route, distance = graph.show_route(start, end)

    if not route:
        return "Tidak ada rute dari asal ke tujuan."

    return f"Rute terpendek (Dijkstra): {' -> '.join(route)} ({distance} m)"


def describe_traversal(graph, start):
    bfs_result = graph.bfs(start)
    dfs_result = graph.dfs(start)

    lines = [
        "BFS (melebar) : " + " -> ".join(bfs_result),
        "DFS (mendalam): " + " -> ".join(dfs_result),
    ]

    unreachable = [n for n in graph.adjacency if n not in bfs_result]

    if unreachable:
        lines.append("Tidak terjangkau dari titik ini: " + ", ".join(unreachable))
    else:
        lines.append("Semua area dapat dijangkau.")

    return "\n".join(lines)


def load_system(data_file):
    """Memuat data tersimpan. Mengembalikan (system, catatan)."""
    system = ParkingService()
    note = ""

    try:
        if storage.load_json(system, data_file):
            note = (
                f"Data sebelumnya dimuat: "
                f"{len(system.registry.active)} kendaraan parkir, "
                f"{len(system.queue)} antre, "
                f"{len(system.history)} catatan riwayat."
            )

    except (ValueError, KeyError, OSError) as err:
        system = ParkingService()
        note = f"Data tersimpan tidak dapat dimuat: {err}. Memulai dari kosong."

    return system, note

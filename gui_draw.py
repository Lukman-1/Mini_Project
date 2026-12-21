"""Fungsi gambar (Canvas) dan tema untuk gui.py.

Berkas ini tidak memuat logika parkir; hanya palet warna, tata letak graph,
dan rutinitas menggambar kendaraan/panah agar gui.py tetap ringkas.
"""

import math

from structures.graph import ENTRY_NODE, EXIT_NODE


# ==================================================
# TEMA
# ==================================================

BG = "#eef1f5"
CARD = "#ffffff"
NAVY = "#14213d"
INK = "#1f2933"
MUTED = "#6b7785"
LINE = "#d5dbe3"

FREE = "#2a9d8f"
FREE_SOFT = "#e3f4f1"
USED = "#e76f51"
USED_SOFT = "#fdebe6"
AMBER = "#f4a261"
AMBER_SOFT = "#fdf1e3"
BLUE = "#3a6ea5"
ROUTE = "#f4a261"
ROUTE_DARK = "#c46a1c"
ASPHALT = "#3d4651"

VEHICLE_COLORS = {"mobil": "#3a6ea5", "motor": "#8e5ea2"}

FONT = "Segoe UI"


def blend(color_a, color_b, ratio):
    """Mencampur dua warna hex; ratio 0 -> a, 1 -> b."""
    ratio = max(0.0, min(1.0, ratio))
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(x + (y - x) * ratio) for x, y in zip(a, b)]
    return "#%02x%02x%02x" % tuple(mixed)


def usage_color(percent):
    """Hijau -> kuning -> merah menurut persentase terisi."""
    if percent <= 50:
        return blend(FREE, "#e9c46a", percent / 50)
    return blend("#e9c46a", USED, (percent - 50) / 50)


# ==================================================
# KENDARAAN
# ==================================================

def draw_vehicle(canvas, cx, cy, category, size, tags=()):
    """Menggambar ikon mobil/motor sederhana dari bentuk dasar."""
    color = VEHICLE_COLORS.get(category, BLUE)
    s = size

    if category == "motor":
        wheel = s * 0.17
        for dx in (-s * 0.30, s * 0.30):
            canvas.create_oval(
                cx + dx - wheel, cy + s * 0.10 - wheel,
                cx + dx + wheel, cy + s * 0.10 + wheel,
                fill=ASPHALT, outline="white", width=2, tags=tags,
            )
        canvas.create_line(
            cx - s * 0.30, cy + s * 0.10, cx - s * 0.05, cy - s * 0.10,
            cx + s * 0.18, cy - s * 0.10, cx + s * 0.30, cy + s * 0.10,
            fill=color, width=max(3, s * 0.09), capstyle="round",
            joinstyle="round", tags=tags,
        )
        canvas.create_line(
            cx + s * 0.18, cy - s * 0.10, cx + s * 0.26, cy - s * 0.26,
            cx + s * 0.40, cy - s * 0.26,
            fill=ASPHALT, width=max(2, s * 0.06), capstyle="round", tags=tags,
        )
        return

    body_w, body_h = s * 0.95, s * 0.30
    top = cy - s * 0.02
    canvas.create_polygon(
        cx - body_w * 0.30, top, cx - body_w * 0.18, top - s * 0.24,
        cx + body_w * 0.18, top - s * 0.24, cx + body_w * 0.32, top,
        fill=color, outline="", tags=tags,
    )
    canvas.create_rectangle(
        cx - body_w / 2, top, cx + body_w / 2, top + body_h,
        fill=color, outline="", tags=tags,
    )
    canvas.create_polygon(
        cx - body_w * 0.24, top - s * 0.03, cx - body_w * 0.14, top - s * 0.19,
        cx - body_w * 0.01, top - s * 0.19, cx - body_w * 0.01, top - s * 0.03,
        fill="#dbe9f6", outline="", tags=tags,
    )
    canvas.create_polygon(
        cx + body_w * 0.03, top - s * 0.03, cx + body_w * 0.03, top - s * 0.19,
        cx + body_w * 0.16, top - s * 0.19, cx + body_w * 0.26, top - s * 0.03,
        fill="#dbe9f6", outline="", tags=tags,
    )
    wheel = s * 0.10
    for dx in (-body_w * 0.28, body_w * 0.28):
        canvas.create_oval(
            cx + dx - wheel, top + body_h - wheel,
            cx + dx + wheel, top + body_h + wheel,
            fill=ASPHALT, outline="white", width=2, tags=tags,
        )


# ==================================================
# GRAPH
# ==================================================

def graph_layout(adjacency):
    """Posisi relatif (0..1) tiap node: gerbang masuk kiri, zona sejajar,
    gerbang keluar di bawah tengah."""
    zones = [n for n in adjacency if n not in (ENTRY_NODE, EXIT_NODE)]
    positions = {}

    if ENTRY_NODE in adjacency:
        positions[ENTRY_NODE] = (0.09, 0.30)

    count = len(zones)

    for i, zone in enumerate(zones):
        x = 0.32 if count == 1 else 0.32 + 0.54 * i / (count - 1)
        positions[zone] = (x, 0.30)

    mid = sum(positions[z][0] for z in zones) / count if count else 0.5

    if EXIT_NODE in adjacency:
        positions[EXIT_NODE] = (mid, 0.84)

    return positions


def edge_pairs(adjacency):
    """Daftar (a, b, jarak, dua_arah) tanpa duplikat untuk jalur dua arah."""
    seen = set()
    result = []

    for a, targets in adjacency.items():
        for b, distance in targets.items():
            if (a, b) in seen:
                continue

            both = a in adjacency.get(b, {})
            seen.add((a, b))

            if both:
                seen.add((b, a))

            result.append((a, b, distance, both))

    return result


def draw_arrow(canvas, p1, p2, radius, color, width, both=False, dash=None):
    """Garis berpanah antar dua lingkaran node; mengembalikan titik tengah."""
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    gap = radius + 3

    sx, sy = x1 + ux * gap, y1 + uy * gap
    ex, ey = x2 - ux * gap, y2 - uy * gap

    arrow = "both" if both else "last"
    canvas.create_line(
        sx, sy, ex, ey, fill=color, width=width, arrow=arrow,
        arrowshape=(11, 13, 5), dash=dash, capstyle="round",
    )

    return (sx + ex) / 2, (sy + ey) / 2


def draw_label_chip(canvas, x, y, text, fg, bg="white", outline=LINE):
    """Label kecil berlatar (dipakai untuk bobot jarak pada graph)."""
    item = canvas.create_text(x, y, text=text, fill=fg, font=(FONT, 9, "bold"))
    x1, y1, x2, y2 = canvas.bbox(item)
    box = canvas.create_rectangle(
        x1 - 4, y1 - 1, x2 + 4, y2 + 1, fill=bg, outline=outline,
    )
    canvas.tag_lower(box, item)


# ==================================================
# TOOLTIP
# ==================================================

class Tooltip:
    """Balon info kecil yang mengikuti kursor di atas widget Canvas."""

    def __init__(self, widget):
        self.widget = widget
        self.window = None

    def show(self, event, text):
        self.hide()
        window = self.window = _make_tip(self.widget, text)
        window.wm_geometry(f"+{event.x_root + 14}+{event.y_root + 14}")

    def move(self, event):
        if self.window is not None:
            self.window.wm_geometry(f"+{event.x_root + 14}+{event.y_root + 14}")

    def hide(self, _event=None):
        if self.window is not None:
            self.window.destroy()
            self.window = None


def _make_tip(widget, text):
    import tkinter as tk

    window = tk.Toplevel(widget)
    window.wm_overrideredirect(True)
    window.attributes("-topmost", True)
    tk.Label(
        window, text=text, justify="left", bg=NAVY, fg="white",
        font=(FONT, 9), padx=9, pady=6,
    ).pack()
    return window

---
title: "Rancangan Struktur Data - Smart Parking Lot Simulator"
subtitle: "Mini Project Praktikum Struktur Data (Python CLI)"
---

# 1. Ringkasan

Program Smart Parking Lot Simulator merupakan simulasi sistem parkir berbasis Python CLI yang memiliki 3 zona dengan total 14 slot parkir.

Pembagian zona parkir:
- Zona A: 5 slot mobil.
- Zona B: 5 slot motor.
- Zona C: 4 slot mobil.

Kendaraan masuk berdasarkan plat nomor dan kategori. Jika slot yang sesuai masih tersedia, kendaraan akan mendapatkan slot parkir. Jika tidak tersedia, kendaraan akan dimasukkan ke antrean. Ketika kendaraan keluar, slot akan dibebaskan dan sistem dapat memproses kendaraan yang sedang menunggu.

Sistem menggunakan beberapa struktur data, yaitu Array List, Dictionary, Set, Doubly Linked List, Queue, Stack, dan Graph.

Struktur data Linked List, Stack, Queue, dan Graph dibuat menggunakan implementasi sendiri dengan Python tanpa menggunakan `collections.deque`, `heapq`, atau library Graph eksternal.

# 2. Alur Program

![Alur masuk, antre, dan keluar](img/alur.png){width=75%}

Diagram di atas menggambarkan proses utama sistem parkir, mulai dari kendaraan datang, validasi plat nomor, pemilihan slot, proses antrean, hingga kendaraan keluar.

Proses utama:
1. Sistem memeriksa apakah plat nomor sudah terdaftar sebagai kendaraan aktif atau sudah berada dalam antrean.
2. Jika plat sudah terdaftar, kendaraan ditolak.
3. Jika belum, sistem mencari slot kosong berdasarkan kategori kendaraan.
4. Jika slot tersedia, kendaraan ditempatkan pada zona yang sesuai.
5. Jika tidak tersedia, kendaraan dimasukkan ke `WaitingQueue`.
6. Ketika kendaraan keluar, sistem menghitung biaya parkir dan membebaskan slot.
7. Sistem memeriksa antrean dan memproses kendaraan yang sesuai dengan slot yang tersedia.

# 3. Graph Area Parkir

![Graph jalur area parkir berarah dan berbobot](img/graph.png){width=100%}

Graph menggambarkan hubungan antara Gerbang Masuk, Zona A, Zona B, Zona C, dan Gerbang Keluar.

Setiap jalur memiliki bobot berupa jarak dalam meter. Informasi jarak digunakan untuk menentukan rute terpendek dan membantu pemilihan zona parkir.

Jarak dari Gerbang Masuk:
- Zona A: 10 meter.
- Zona B: 25 meter.
- Zona C: 40 meter.

Graph menggunakan adjacency list untuk menyimpan hubungan antar-node.

# 4. Pemilihan Struktur Data

| Struktur Data | Penerapan | Alasan Pemilihan | File |
|---|---|---|---|
| Array List | `ParkingLot.slots` | Menyimpan seluruh slot dan memudahkan pencarian slot kosong. | `services/parking_lot.py` |
| Dictionary | `VehicleRegistry.active` | Menyimpan kendaraan aktif berdasarkan plat nomor agar mudah dicari. | `services/vehicle_registry.py` |
| Set | `VehicleRegistry.active_plates` | Membantu memeriksa plat kendaraan yang sedang aktif dan mencegah duplikasi. | `services/vehicle_registry.py` |
| Doubly Linked List | `ParkingHistory` | Menyimpan riwayat masuk-keluar dan memungkinkan navigasi dua arah. | `structures/linked_list.py` |
| Queue | `WaitingQueue` | Mengatur antrean kendaraan menggunakan prinsip FIFO. | `structures/queue.py` |
| Stack | `AuditStack` | Menyimpan aksi terakhir untuk mendukung fitur Undo menggunakan prinsip LIFO. | `structures/stack.py` |
| Graph | `ParkingGraph` | Merepresentasikan hubungan antar-area dan jarak jalur parkir. | `structures/graph.py` |

# 5. Rancangan Tiap Struktur Data

## 5.1 Array List, Dictionary, dan Set (Anggota 1)

Array List digunakan untuk menyimpan seluruh objek slot parkir pada `ParkingLot.slots`.

Setiap slot memiliki informasi seperti:
- ID slot.
- Zona.
- Kategori kendaraan.
- Plat kendaraan jika sedang terisi.

Slot dianggap kosong apabila belum memiliki kendaraan.

Pemilihan slot dilakukan berdasarkan:
1. Kategori kendaraan yang sesuai.
2. Zona dengan jarak terdekat dari Gerbang Masuk.
3. Nomor slot terkecil apabila terdapat beberapa pilihan.

Dictionary digunakan untuk menyimpan informasi kendaraan yang sedang aktif melalui `VehicleRegistry.active`.

Set digunakan untuk mencatat plat kendaraan aktif melalui `VehicleRegistry.active_plates`.

Ketiga struktur tersebut saling mendukung agar data kendaraan dan kondisi slot tetap konsisten.

Operasi yang digunakan antara lain:
- `find_available_slot(category)`
- `occupy()`
- `release()`
- `get_slot()`
- `register_entry()`
- `register_exit()`
- `counts()`

## 5.2 Queue (Anggota 2)

Queue digunakan untuk menyimpan kendaraan yang belum mendapatkan slot parkir.

Implementasinya menggunakan Singly Linked List dengan penunjuk bagian depan dan belakang antrean.

Prinsip yang digunakan adalah FIFO (First In First Out), yaitu kendaraan yang lebih dahulu masuk antrean akan diprioritaskan.

| Operasi | Fungsi | Kompleksitas |
|---|---|---|
| `enqueue(x)` | Menambahkan kendaraan ke belakang antrean. | O(1) |
| `dequeue()` | Mengambil kendaraan dari depan antrean. | O(1) |
| `front()` | Melihat kendaraan paling depan. | O(1) |
| `rear()` | Melihat kendaraan paling belakang. | O(1) |
| `dequeue_for(kategori)` | Mengambil kendaraan paling awal yang sesuai kategori slot. | O(n) |
| `remove(plat)` | Menghapus kendaraan berdasarkan plat. | O(n) |
| `insert(i, x)` | Menyisipkan kendaraan pada posisi tertentu. | O(n) |

Antrean diproses berdasarkan kategori kendaraan. Contohnya, ketika slot mobil tersedia, sistem akan mencari kendaraan mobil paling awal yang sedang menunggu.

## 5.3 Doubly Linked List (Anggota 2)

Doubly Linked List digunakan pada `ParkingHistory` untuk menyimpan riwayat kendaraan masuk dan keluar.

Setiap node memiliki:
- `record`: data riwayat.
- `prev`: hubungan ke node sebelumnya.
- `next`: hubungan ke node berikutnya.

Struktur ini memiliki penunjuk `head`, `tail`, dan `current`.

| Operasi | Fungsi |
|---|---|
| `append(record)` | Menambahkan catatan riwayat di bagian akhir. |
| `previous()` | Berpindah ke catatan sebelumnya. |
| `next()` | Berpindah ke catatan berikutnya. |
| `remove_last()` | Menghapus catatan terakhir ketika diperlukan oleh Undo. |
| `to_list(reverse)` | Mengambil seluruh riwayat dalam urutan maju atau mundur. |
| `position()` | Menampilkan posisi catatan yang sedang dibuka. |

Struktur ini digunakan pada menu 5 untuk menampilkan riwayat dan melakukan navigasi catatan.

## 5.4 Stack (Anggota 3)

Stack digunakan untuk mencatat aksi yang dilakukan pada sistem parkir dan mendukung fitur Undo.

Implementasi Stack menggunakan Singly Linked List dengan penunjuk `top`.

Prinsip yang digunakan adalah LIFO (Last In First Out), yaitu aksi terakhir yang masuk akan menjadi aksi pertama yang diambil.

Operasi utama:

| Operasi | Fungsi | Kompleksitas |
|---|---|---|
| `push(data)` | Menambahkan aksi ke bagian atas Stack. | O(1) |
| `pop()` | Mengambil dan menghapus aksi paling atas. | O(1) |
| `peek()` | Melihat aksi paling atas tanpa menghapusnya. | O(1) |
| `is_empty()` | Memeriksa apakah Stack kosong. | O(1) |

`AuditStack` digunakan oleh `ParkingService` untuk menyimpan informasi aksi yang dapat dibatalkan.

Fitur Undo tersedia pada menu 7.

Karena menggunakan prinsip LIFO, aksi yang lebih baru harus dibatalkan terlebih dahulu sebelum aksi sebelumnya dapat dibatalkan.

## 5.5 Graph (Anggota 3)

Graph digunakan untuk menggambarkan hubungan antar-area parkir.

Implementasinya menggunakan adjacency list dengan bentuk umum:

```python
{
    "Gerbang Masuk": {"Zona A": 10},
    "Zona A": {"Zona B": 15}
}
```

Graph memiliki beberapa operasi:

| Operasi | Fungsi | Kompleksitas |
|---|---|---|
| `add_zone()` | Menambahkan node atau zona. | O(1) rata-rata |
| `add_path()` | Menambahkan jalur antar-node. | O(1) rata-rata |
| `show_route()` | Mencari rute terpendek menggunakan Dijkstra. | O(V²) |
| `bfs()` | Menelusuri graph secara melebar menggunakan Queue. | O(V + E) |
| `dfs()` | Menelusuri graph secara mendalam menggunakan Stack. | O(V + E) |
| `reachable()` | Memeriksa keterjangkauan antar-node. | O(V + E) |

Keterangan:
- V adalah jumlah node.
- E adalah jumlah hubungan atau sisi pada graph.

Pada antarmuka program, fitur Graph berada di menu 6 dengan dua submenu:

1. Dijkstra: mencari rute terpendek berdasarkan jarak.
2. BFS/DFS: menelusuri keterhubungan area parkir.

# 6. Integrasi Struktur Data dengan Menu Program

Berikut hubungan antara menu utama dan struktur data yang digunakan.

| Menu | Fitur | Struktur Data yang Terlibat |
|---|---|---|
| 1 | Tampilkan denah dan status slot | Array List, Dictionary |
| 2 | Kendaraan masuk | Array List, Dictionary, Set, Graph, Queue, Stack |
| 3 | Kendaraan keluar | Dictionary, Set, Doubly Linked List, Stack, Queue, Graph |
| 4 | Tampilkan antrean | Queue |
| 5 | Riwayat masuk-keluar dan laporan | Doubly Linked List |
| 6 | Jalur / rute antar-zona | Graph, Dijkstra, BFS, DFS |
| 7 | Undo aksi terakhir | Stack |
| 8 | Cari kendaraan berdasarkan plat | Dictionary, Queue |
| 9 | Batalkan kendaraan dari antrean | Queue, Stack |
| 10 | Jalankan demo skenario | Integrasi seluruh proses parkir |
| 0 | Simpan dan keluar | JSON melalui `storage.py` |

**Catatan perubahan antarmuka:**

- Laporan digabungkan dengan riwayat pada menu 5.
- Dijkstra dan BFS/DFS digabungkan dalam submenu menu 6.
- Demo skenario berada pada menu 10.
- Ekspor CSV tidak lagi ditampilkan sebagai pilihan menu utama.
- Data parkir tetap disimpan menggunakan format JSON.

# 7. Aturan dan Batasan Sistem

1. Kategori kendaraan yang diterima adalah mobil dan motor.
2. Slot hanya dapat ditempati oleh kendaraan dengan kategori yang sesuai.
3. Zona A memiliki 5 slot mobil.
4. Zona B memiliki 5 slot motor.
5. Zona C memiliki 4 slot mobil.
6. Tarif mobil adalah Rp5.000 per jam.
7. Tarif motor adalah Rp2.000 per jam.
8. Durasi parkir dibulatkan ke atas dengan durasi minimum 1 jam.
9. Plat kendaraan aktif tidak boleh terdaftar dua kali.
10. Kendaraan yang sudah berada dalam antrean tidak boleh masuk antrean kembali dengan plat yang sama.
11. Antrean diproses berdasarkan FIFO untuk kategori yang sesuai.
12. Undo menggunakan prinsip LIFO dan hanya dapat dilakukan apabila urutan aksi masih memungkinkan.
13. Data parkir disimpan dalam file JSON dan dimuat kembali ketika program dijalankan.
14. Riwayat Undo tidak disimpan sebagai riwayat aksi yang dapat dibatalkan antar-sesi.

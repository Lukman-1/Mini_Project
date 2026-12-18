# Smart Parking Lot Simulator

Mini Project Praktikum Struktur Data: simulasi sistem area parkir berbasis Python CLI untuk petugas parkir. Sistem ini menggunakan 3 zona dengan total 14 slot parkir.

Proyek ini menerapkan beberapa struktur data yang dipelajari dalam praktikum, yaitu Array List, Dictionary, Set, Linked List, Stack, Queue, dan Graph. Implementasi struktur data utama dibuat sendiri tanpa menggunakan library eksternal.

## Menjalankan Program

Pastikan Python 3.8 atau versi yang lebih baru sudah terpasang.

Jalankan perintah berikut dari dalam folder `mini_project/`:

```bash
python main.py
```

Untuk menjalankan versi GUI (Tkinter, sudah termasuk di instalasi Python standar):

```bash
python gui.py
```

GUI menampilkan denah slot berwarna (hijau = kosong, merah = terisi) serta tab Kendaraan, Antrean, Riwayat, Rute, dan Laporan. Data tetap disimpan otomatis ke `data/parking_data.json` dan dipakai bersama versi CLI.

Untuk menjalankan seluruh unit test:

```bash
python -m unittest discover -v
```

## Struktur Folder

```text
mini_project/
├── main.py
├── gui.py
├── models/
│   ├── data_model.py
│   └── node.py
├── structures/
│   ├── linked_list.py
│   ├── stack.py
│   ├── queue.py
│   └── graph.py
├── services/
│   ├── parking_lot.py
│   ├── vehicle_registry.py
│   ├── project_service.py
│   └── storage.py
├── data/
│   └── parking_data.json
├── tests/
├── docs/
└── README.md
```

Keterangan:
- `main.py`: antarmuka CLI dan pengaturan menu utama.
- `gui.py`: antarmuka GUI (Tkinter) yang memakai `ParkingService` yang sama.
- `models/`: model kendaraan, slot, antrean, dan node.
- `structures/`: implementasi struktur data.
- `services/`: pengelolaan parkir, kendaraan, proses sistem, dan penyimpanan data.
- `data/`: tempat penyimpanan data parkir dalam format JSON.
- `tests/`: unit test untuk memeriksa fungsi sistem.
- `docs/`: dokumentasi rancangan, diagram, dan proses pengembangan.

## Menu Program

Berikut susunan menu utama terbaru:

| No. | Menu | Fungsi |
|---|---|---|
| 1 | Tampilkan denah & status slot | Menampilkan kondisi slot pada setiap zona. |
| 2 | Kendaraan masuk | Memproses kendaraan yang masuk ke area parkir. |
| 3 | Kendaraan keluar | Memproses kendaraan keluar dan menghitung biaya parkir. |
| 4 | Tampilkan antrean | Menampilkan kendaraan yang sedang menunggu slot. |
| 5 | Riwayat masuk-keluar & laporan | Menampilkan laporan parkir dan navigasi riwayat transaksi. |
| 6 | Jalur / rute antar-zona | Membuka submenu Dijkstra dan BFS/DFS. |
| 7 | Undo aksi terakhir | Membatalkan aksi terakhir yang masih dapat di-undo. |
| 8 | Cari kendaraan (plat) | Mencari kendaraan berdasarkan nomor plat. |
| 9 | Batalkan kendaraan dari antrean | Menghapus kendaraan dari daftar antrean. |
| 10 | Jalankan demo skenario | Menjalankan simulasi proses parkir secara otomatis. |
| 0 | Simpan & keluar | Menyimpan data dan mengakhiri program. |

### Submenu 6: Jalur / Rute Antar-Zona

Menu ini memiliki dua pilihan:

| No. | Submenu | Fungsi |
|---|---|---|
| 1 | Dijkstra | Mencari rute terpendek berdasarkan jarak. |
| 2 | BFS / DFS | Menelusuri keterhubungan area menggunakan Breadth First Search dan Depth First Search. |
| 0 | Kembali | Kembali ke menu utama. |

### Navigasi Riwayat

Pada menu nomor 5, pengguna dapat menggunakan perintah berikut:

- `p`: melihat catatan sebelumnya.
- `n`: melihat catatan berikutnya.
- `l`: menampilkan seluruh riwayat.
- `q`: kembali ke menu utama.

Pada pengisian data, ketik `0` atau `batal` untuk membatalkan input dan kembali ke menu utama, kecuali pada input yang memang menggunakan angka 0 sebagai nilai.

## Struktur Data yang Digunakan

| Struktur Data | Penerapan |
|---|---|
| Array List | `ParkingLot.slots` untuk menyimpan daftar slot parkir. |
| Dictionary | `VehicleRegistry.active` untuk menyimpan data kendaraan aktif berdasarkan plat nomor. |
| Set | `VehicleRegistry.active_plates` untuk membantu mencegah plat nomor aktif ganda. |
| Doubly Linked List | `ParkingHistory` untuk menyimpan dan menavigasi riwayat transaksi. |
| Queue | `WaitingQueue` untuk mengatur antrean kendaraan dengan prinsip FIFO. |
| Stack | `AuditStack` untuk mencatat aksi dan mendukung fitur Undo. |
| Graph | `ParkingGraph` untuk merepresentasikan hubungan gerbang dan zona parkir. |

## Algoritma yang Digunakan

### 1. Dijkstra
Digunakan untuk mencari rute dengan jarak terpendek antara dua titik pada graph parkir.

### 2. BFS (Breadth First Search)
Digunakan untuk menelusuri hubungan antar-area dengan pendekatan melebar.

### 3. DFS (Depth First Search)
Digunakan untuk menelusuri hubungan antar-area dengan pendekatan mendalam.

### 4. FIFO (First In First Out)
Digunakan pada antrean kendaraan. Kendaraan yang masuk antrean lebih dahulu akan mendapatkan prioritas sesuai kategori ketika slot tersedia.

## Aturan Sistem Parkir

- Zona A memiliki 5 slot untuk mobil.
- Zona B memiliki 5 slot untuk motor.
- Zona C memiliki 4 slot untuk mobil.
- Total kapasitas parkir adalah 14 slot.
- Slot dipilih berdasarkan kategori kendaraan, jarak zona dari gerbang masuk, kemudian nomor slot terkecil.
- Jika slot sesuai kategori tidak tersedia, kendaraan akan masuk ke antrean.
- Ketika slot tersedia, sistem memproses antrean berdasarkan prinsip FIFO per kategori.
- Tarif mobil adalah Rp5.000 per jam.
- Tarif motor adalah Rp2.000 per jam.
- Perhitungan biaya dibulatkan ke atas dengan durasi minimum 1 jam.
- Fitur Undo digunakan untuk membatalkan aksi terakhir yang masih memenuhi ketentuan sistem.

## Penyimpanan Data

Data parkir disimpan secara otomatis dalam file:

```text
data/parking_data.json
```

Data tersebut dimuat kembali ketika program dijalankan.

Fitur penyimpanan menggunakan format JSON melalui `services/storage.py`. Fungsi ekspor CSV tidak lagi tersedia pada menu utama.

## Pengujian

Pengujian dilakukan menggunakan modul `unittest` bawaan Python.

Jalankan:

```bash
python -m unittest discover -v
```

Pengujian mencakup fungsi kendaraan masuk dan keluar, pengelolaan antrean, riwayat, Undo, pencarian kendaraan, graph, serta fitur lainnya.

Pada pemeriksaan terakhir setelah revisi struktur data dan layanan sistem, seluruh 36 unit test berhasil dijalankan.

## Pembagian Tugas

| Anggota | Tanggung Jawab | File |
|---|---|---|
| 1 | Slot, zona, kendaraan, Array List, Dictionary, dan Set | `models/data_model.py`, `services/parking_lot.py`, `services/vehicle_registry.py` |
| 2 | Queue, Doubly Linked List, dan proses kendaraan masuk-keluar | `structures/queue.py`, `structures/linked_list.py`, `models/node.py`, `services/project_service.py` |
| 3 | Graph, Stack, audit, Undo, dan integrasi laporan | `structures/graph.py`, `structures/stack.py`, `services/project_service.py`, `services/storage.py` |

## Dokumentasi Tambahan

Dokumentasi rancangan struktur data, diagram sistem, dan tahapan pengerjaan dapat ditemukan di folder `docs/`.

---

**Smart Parking Lot Simulator**  
Mini Project Praktikum Struktur Data

# Panduan Tahap demi Tahap (3 Anggota)

Dokumen ini digunakan sebagai panduan bagi setiap anggota untuk memahami bagian program, melakukan pengujian, dan mempersiapkan demonstrasi Smart Parking Lot Simulator.

Seluruh anggota diharapkan memahami bagian tugas masing-masing serta mengetahui hubungan antarbagian dalam sistem.

## Tahap 0 - Persiapan Bersama

1. Pastikan Python versi 3.8 atau lebih baru sudah terpasang (`python --version`).
2. Buka terminal pada folder `mini_project/`.
3. Jalankan `python -m unittest discover -v` untuk memeriksa seluruh unit test.
4. Jalankan `python main.py` untuk membuka program.
5. Coba menu 10 untuk melihat demo skenario secara otomatis.
6. Baca `docs/rancangan_struktur_data.md` bersama-sama.

## Anggota 1 - Slot, Zona, Kendaraan, Array List, Dictionary, dan Set

| Tahap | Kerjakan / Pelajari | File |
|---|---|---|
| 1 | Pahami class `Vehicle`, `Slot`, `WaitingEntry`, dan fungsi `normalize_plate`. | `models/data_model.py` |
| 2 | Pahami layout zona (`DEFAULT_LAYOUT`) dan pembuatan slot ke dalam list. | `services/parking_lot.py` |
| 3 | Pahami `find_available_slot()` untuk mencari slot berdasarkan kategori, jarak zona, dan nomor slot. | `services/parking_lot.py` |
| 4 | Pahami fungsi `show_slots()`, `occupy()`, `release()`, dan `counts()`. | `services/parking_lot.py` |
| 5 | Pahami Dictionary `active` dan Set `active_plates` pada `VehicleRegistry`. | `services/vehicle_registry.py` |
| 6 | Coba tampilkan denah, masukkan kendaraan, dan cari kendaraan berdasarkan plat. | `main.py` |

**Yang perlu bisa dijelaskan:**

- Mengapa Array List digunakan untuk menyimpan slot parkir.
- Perbedaan fungsi Dictionary dan Set.
- Bagaimana sistem mencari slot berdasarkan kategori kendaraan.
- Bagaimana sistem mencegah plat nomor aktif yang sama.

**Menu untuk demonstrasi:**
- Menu 1: Tampilkan denah dan status slot.
- Menu 2: Kendaraan masuk.
- Menu 8: Cari kendaraan berdasarkan plat.

## Anggota 2 - Queue, Doubly Linked List, dan Proses Kendaraan Masuk-Keluar

| Tahap | Kerjakan / Pelajari | File |
|---|---|---|
| 1 | Pahami `Node` dan `HistoryNode`, termasuk hubungan `prev` dan `next`. | `models/node.py` |
| 2 | Pahami operasi Queue seperti `enqueue()`, `dequeue()`, `front()`, dan `rear()`. | `structures/queue.py` |
| 3 | Pahami `WaitingQueue`, terutama `dequeue_for()`, `remove()`, dan `insert()`. | `structures/queue.py` |
| 4 | Pahami `ParkingHistory`, termasuk `append()`, `previous()`, `next()`, dan `remove_last()`. | `structures/linked_list.py` |
| 5 | Pelajari alur `arrive()` dan `depart()`, mulai dari validasi, pencarian slot, antrean, hingga perhitungan tarif. | `services/project_service.py` |
| 6 | Coba masukkan kendaraan sampai kapasitas mobil penuh, kemudian periksa proses antrean dan riwayat. | `main.py` |

**Yang perlu bisa dijelaskan:**

- Mengapa Queue menggunakan prinsip FIFO.
- Mengapa Doubly Linked List cocok untuk navigasi riwayat maju dan mundur.
- Bagaimana kendaraan masuk ke antrean ketika slot penuh.
- Bagaimana kendaraan dari antrean mendapatkan slot ketika tersedia.
- Bagaimana sistem menghitung biaya parkir.

**Menu untuk demonstrasi:**
- Menu 2: Kendaraan masuk.
- Menu 3: Kendaraan keluar.
- Menu 4: Tampilkan antrean.
- Menu 5: Riwayat masuk-keluar dan laporan.
- Menu 9: Batalkan kendaraan dari antrean.

## Anggota 3 - Graph, Stack, Undo, dan Integrasi Laporan

| Tahap | Kerjakan / Pelajari | File |
|---|---|---|
| 1 | Pahami `Stack`, termasuk operasi `push()`, `pop()`, dan `peek()`. | `structures/stack.py` |
| 2 | Pahami `ParkingGraph`, adjacency list, `add_zone()`, dan `add_path()`. | `structures/graph.py` |
| 3 | Pahami algoritma Dijkstra, BFS, dan DFS. | `structures/graph.py` |
| 4 | Pelajari fungsi `undo()` dan jenis aksi yang dapat dibatalkan. | `services/project_service.py` |
| 5 | Pahami `report()`, `zone_stats()`, dan `is_consistent()`. | `services/project_service.py` |
| 6 | Pahami proses penyimpanan dan pemuatan data menggunakan JSON. | `services/storage.py` |
| 7 | Coba submenu Dijkstra, BFS/DFS, Undo, serta tampilan laporan. | `main.py` |

**Yang perlu bisa dijelaskan:**

- Bagaimana Graph menggambarkan hubungan antar-area parkir.
- Perbedaan Dijkstra, BFS, dan DFS.
- Mengapa Stack menggunakan prinsip LIFO.
- Bagaimana proses Undo membatalkan aksi terakhir.
- Apa yang diperiksa oleh `is_consistent()`.
- Bagaimana laporan parkir dihasilkan dari data sistem.

**Menu untuk demonstrasi:**
- Menu 5: Riwayat masuk-keluar dan laporan.
- Menu 6: Jalur / rute antar-zona.
  - Submenu 1: Dijkstra.
  - Submenu 2: BFS/DFS.
- Menu 7: Undo aksi terakhir.
- Menu 10: Demo skenario.

## Tahap Akhir Bersama - Pengujian, Dokumentasi, dan Presentasi

1. **Pengujian program**

   Jalankan perintah berikut:

   ```bash
   python -m unittest discover -v
   ```

   Pastikan seluruh unit test berhasil. Catatan skenario pengujian tersedia di `docs/bukti_pengujian.md`.

2. **Dokumentasi**

   Pelajari dokumen berikut:
   - `docs/rancangan_struktur_data.md`
   - `docs/bukti_pengujian.md`
   - `docs/PANDUAN_TAHAPAN.md`

   Pastikan diagram dan penjelasan sesuai dengan implementasi program terbaru.

3. **README**

   Periksa `README.md` untuk memastikan deskripsi proyek, struktur folder, cara menjalankan program, dan susunan menu sudah sesuai.

4. **Persiapan presentasi**

   Saran pembagian presentasi:
   - Anggota 1: pengenalan sistem, slot, zona, kendaraan, Array List, Dictionary, dan Set.
   - Anggota 2: Queue, Doubly Linked List, kendaraan masuk-keluar, dan riwayat.
   - Anggota 3: Graph, Dijkstra, BFS/DFS, Stack, Undo, dan laporan.
   - Seluruh anggota: demonstrasi program dan sesi tanya jawab.

5. **Latihan tanya jawab**

   Siapkan penjelasan mengenai:
   - Alasan pemilihan setiap struktur data.
   - Perbedaan FIFO dan LIFO.
   - Cara sistem menangani plat nomor ganda.
   - Apa yang terjadi ketika kendaraan keluar tanpa pernah masuk.
   - Bagaimana antrean diproses ketika slot tersedia.
   - Bagaimana sistem menentukan rute terpendek.

## Skenario Demo yang Disarankan

Urutan berikut dapat digunakan ketika melakukan demonstrasi program:

1. **Menu 1:** tampilkan denah dan status slot parkir.
2. **Menu 2:** masukkan kendaraan `B123` dengan kategori mobil.
3. **Menu 2:** masukkan kendaraan `B124` dengan kategori mobil.
4. **Menu 2:** coba masukkan kembali `B123` untuk memperlihatkan validasi plat ganda.
5. **Menu 4:** tampilkan antrean kendaraan jika kapasitas kategori terkait sudah penuh.
6. **Menu 3:** keluarkan kendaraan untuk memperlihatkan pembebasan slot dan pemrosesan antrean.

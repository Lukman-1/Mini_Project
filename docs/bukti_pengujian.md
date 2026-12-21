# Bukti Pengujian - Smart Parking Lot Simulator

Seluruh output di bawah dihasilkan dengan menjalankan program (`ParkingService`) secara langsung. Waktu pengujian dibuat tetap (simulasi) agar hasil dapat dijalankan kembali dengan output yang sama.

Pengujian otomatis juga tersedia di folder `tests/` dan dapat dijalankan menggunakan perintah:

```bash
python -m unittest discover -v
```

## A. Skenario Normal dan Pengujian Minimal

### A1. Contoh Skenario Panduan (Zona A: A01, A02)

| Input | Output Program |
|---|---|
| Masuk B123 (mobil) | B123 menempati slot A01 (Zona A) |
| Masuk B124 (mobil) | B124 menempati slot A02 (Zona A) |
| Keluar B123 setelah 1 jam | B123 keluar dari A01, 1 jam, Rp5.000 |
| Periksa status slot A01 | Slot A01 kosong |
| Masuk B125 (mobil) | B125 menempati slot A01 (Zona A) |

**Hasil: LULUS**

### A2. Plat Nomor Aktif Tidak Boleh Masuk Dua Kali

| Input | Output Program |
|---|---|
| Masuk B123 (mobil) | B123 menempati slot A01 (Zona A) |
| Masuk lagi `b 123` (plat sama, huruf kecil dan spasi) | Gagal: Kendaraan B123 masih tercatat aktif di area parkir. |

**Hasil: LULUS**

### A3. Slot yang Terisi Tidak Dapat Diberikan kepada Kendaraan Lain

| Input | Output Program |
|---|---|
| Masuk B1 (mobil) | B1 menempati slot A01 (Zona A) |
| Masuk B2 (mobil), slot mobil sudah penuh | B2 masuk antrean posisi 1 |
| Paksa isi A01 untuk B2 | Gagal: Slot A01 sudah terisi oleh B1. |

**Hasil: LULUS**

### A4. Kendaraan Keluar Harus Memiliki Catatan Masuk Aktif

| Input | Output Program |
|---|---|
| Keluar B999 (belum pernah masuk) | Gagal: Kendaraan B999 tidak memiliki catatan masuk aktif. |
| Masuk B1 (mobil) | B1 menempati slot A01 (Zona A) |
| Keluar B1 setelah 1 jam | B1 keluar dari A01, 1 jam, Rp5.000 |
| Keluar B1 untuk kedua kalinya | Gagal: Kendaraan B1 tidak memiliki catatan masuk aktif. |

**Hasil: LULUS**

### A5. Antrean Diproses Sesuai FIFO

| Input | Output Program |
|---|---|
| Masuk X1 (mobil) | X1 menempati slot A01 (Zona A) |
| Masuk Q1 (mobil) | Q1 masuk antrean posisi 1 |
| Masuk Q2 (mobil) | Q2 masuk antrean posisi 2 |
| Masuk Q3 (mobil) | Q3 masuk antrean posisi 3 |
| Keluar X1 setelah 1 jam | X1 keluar dari A01, 1 jam, Rp5.000; Q1 dari antrean menempati A01 |
| Keluar Q1 setelah 1 jam | Q1 keluar dari A01, 1 jam, Rp5.000; Q2 dari antrean menempati A01 |
| Keluar Q2 setelah 1 jam | Q2 keluar dari A01, 1 jam, Rp5.000; Q3 dari antrean menempati A01 |

**Hasil: LULUS**

### A6. Jumlah Slot Kosong dan Terisi Selalu Konsisten

| Input | Output Program | Kondisi Slot |
|---|---|---|
| Masuk B1 (mobil) | B1 menempati A01 | Total 14, terisi 1, kosong 13 |
| Masuk D1 (motor) | D1 menempati B01 | Total 14, terisi 2, kosong 12 |
| Masuk B2 (mobil) | B2 menempati A02 | Total 14, terisi 3, kosong 11 |
| Keluar B1 setelah 2 jam | B1 keluar dari A01, 2 jam, Rp10.000 | Total 14, terisi 2, kosong 12 |
| Undo | Keluar B1 dibatalkan; slot A01 terisi kembali | Total 14, terisi 3, kosong 11 |

Seluruh kondisi menunjukkan bahwa jumlah slot terisi dan kosong tetap sesuai dengan kapasitas parkir.

**Hasil: LULUS**

### A7. Undo Berurutan Menggunakan Stack

| Input | Output Program |
|---|---|
| Masuk B1 | B1 menempati slot A01 (Zona A) |
| Masuk B2 saat slot penuh | B2 masuk antrean posisi 1 |
| Keluar B1 | B1 keluar dari A01; B2 dari antrean menempati A01 |
| Undo 1 | Proses masuk B2 dibatalkan; B2 kembali ke depan antrean |
| Undo 2 | Proses keluar B1 dibatalkan; slot A01 terisi kembali |

**Hasil: LULUS**

### A8. Perhitungan Tarif Parkir

Perhitungan tarif menggunakan pembulatan ke atas dengan durasi minimal 1 jam.

| Input | Output Program |
|---|---|
| Mobil parkir selama 2,5 jam | B1 keluar dari A01, 3 jam, Rp15.000 |
| Motor parkir selama 5 menit | D1 keluar dari B01, 1 jam, Rp2.000 |

**Hasil: LULUS**

## B. Kondisi Tepi dan Input Tidak Valid

| Kondisi | Output Program |
|---|---|
| Plat nomor kosong | Gagal: Plat nomor tidak boleh kosong. |
| Plat berisi simbol `B-12#` | Gagal: Plat nomor hanya boleh berisi huruf dan angka. |
| Kategori kendaraan `truk` | Gagal: Kategori harus salah satu dari: mobil, motor. |
| Undo saat belum ada aksi | Gagal: Tidak ada aksi yang dapat dibatalkan. |
| Riwayat kosong, `previous()` | `None` (tidak ada catatan) |
| Membatalkan antrean dengan plat yang tidak ada | Gagal: Kendaraan ZZ9 tidak ada dalam antrean. |
| Keluar dengan waktu lebih awal dari waktu masuk | Gagal: Waktu keluar tidak boleh lebih awal dari waktu masuk. |
| Memeriksa slot A01 setelah proses keluar gagal | Slot tetap terisi oleh B1 |
| Mencari rute ke zona yang tidak ada | Gagal: Node 'Zona Z' tidak ada di graph. |
| Mencari plat nomor yang tidak ada | `None` |

**Hasil: LULUS**

## C. Pengujian Rute dan Keterhubungan Graph

| Operasi | Output |
|---|---|
| Rute terpendek Gerbang Masuk ke Zona C | Gerbang Masuk → Zona A → Zona B → Zona C (40 m) |
| Rute terpendek Zona C ke Gerbang Keluar | Zona C → Gerbang Keluar (10 m) |
| BFS dari Gerbang Masuk | Gerbang Masuk → Zona A → Zona B → Gerbang Keluar → Zona C |
| DFS dari Gerbang Masuk | Gerbang Masuk → Zona A → Zona B → Zona C → Gerbang Keluar |

**Hasil: LULUS**

## D. Pengujian Otomatis

Pengujian otomatis dilakukan menggunakan modul `unittest` yang tersedia di Python.

Perintah pengujian:

```bash
python -m unittest discover -v
```

Pengujian mencakup beberapa bagian, antara lain:

1. Pengujian struktur data.
2. Pengujian kendaraan masuk dan keluar.
3. Pengujian antrean FIFO.
4. Pengujian pembatalan antrean.
5. Pengujian Undo.
6. Pengujian pencarian kendaraan.
7. Pengujian rute menggunakan Graph.
8. Pengujian penyimpanan dan konsistensi data.

**Hasil: LULUS berdasarkan hasil pengujian otomatis yang dijalankan.**

## Ringkasan Hasil Pengujian

| No. | Skenario Pengujian | Hasil |
|---|---|---|
| A1 | Contoh skenario panduan | LULUS |
| A2 | Plat nomor aktif tidak boleh masuk dua kali | LULUS |
| A3 | Slot terisi tidak dapat diberikan kepada kendaraan lain | LULUS |
| A4 | Kendaraan keluar harus memiliki catatan masuk aktif | LULUS |
| A5 | Antrean diproses sesuai FIFO | LULUS |
| A6 | Jumlah slot kosong dan terisi selalu konsisten | LULUS |
| A7 | Undo berurutan menggunakan Stack | LULUS |
| A8 | Perhitungan tarif parkir | LULUS |
| B | Kondisi tepi dan input tidak valid | LULUS |
| C | Rute dan keterhubungan Graph | LULUS |
| D | Pengujian otomatis menggunakan unittest | LULUS |

## Kesimpulan

Berdasarkan skenario pengujian yang telah dilakukan, fitur utama Smart Parking Lot Simulator berjalan sesuai dengan fungsi yang diharapkan. Sistem dapat menangani proses kendaraan masuk dan keluar, pengelolaan antrean, pembatalan antrean, Undo, perhitungan tarif, pencarian kendaraan, serta pencarian rute menggunakan Graph.

Pengujian juga dilakukan terhadap kondisi input tidak valid untuk memastikan sistem dapat memberikan pesan kesalahan yang sesuai.
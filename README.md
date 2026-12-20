# RouteEase — Visualisasi CSP untuk Rute Wisata (TSPTW / SOP)

Aplikasi visualisasi algoritma CSP untuk masalah **rute wisata terbatas waktu**:
tur terbuka yang wajib mengunjungi semua destinasi, masing-masing dengan jam buka-tutup,
durasi kunjungan, dan (opsional) batasan urutan kunjungan (prasyarat).

Bukan game: pengguna **menyusun** destinasi dan constraint lewat editor, lalu melihat
**animasi langkah-demi-langkah** algoritma pencarian menemukan rute optimal.

## Struktur folder

```
logic.py                     # MODEL + SOLVER CSP (Backtracking + EDF + FC + B&B) + skenario
main.py                      # aplikasi pygame (Menu, Editor, Visualisasi, Perbandingan)
demo_cli.py                  # demo solver di terminal
test_solver.py               # uji solver vs brute force + kasus tepi + skenario
test_ui.py                   # uji antarmuka tanpa jendela (klik & keyboard sintetis)
API.md                       # dokumentasi antarmuka logic untuk tim pygame
LAPORAN.md                   # laporan proyek (model, algoritma, hasil uji)
TUTORIAL.md                  # tutorial menjalankan aplikasi langkah demi langkah
data/sample_scenarios.json   # 6 skenario contoh (termasuk 2 yang mustahil)
assets/                      # ilustrasi mockup PNG: peta, 13 ikon medallion, asset_sheet.png + brief
tools/make_assets.py         # generator ilustrasi aset + lembar pratinjau
screenshots/                 # hasil render --selftest (dokumentasi)
```

## Menjalankan

```bash
pip install pygame
python main.py                # buka aplikasi visualisasi
python main.py --selftest     # uji otomatis semua layar tanpa jendela
python test_solver.py         # uji solver vs brute force (semua harus LULUS)
python test_ui.py             # uji antarmuka tanpa jendela (harus UI TEST LULUS)
python demo_cli.py            # daftar skenario
python demo_cli.py 0          # jalankan skenario 0 (kedua objektif)
python tools/make_assets.py   # buat ulang ilustrasi aset PNG
```

Panduan lengkap: **`TUTORIAL.md`**. Ringkasan ilmiah: **`LAPORAN.md`**.

## Layar

- **Menu** — pilih 6 skenario contoh (Kota Lama Santai, Rute Wajib Urut, Jendela Ketat,
  Sore Santai (Jarak vs Waktu), dan dua skenario Mustahil) atau buat skenario sendiri.
- **Editor** — klik peta untuk menambah destinasi, seret ikon untuk memindahkan,
  atur jam buka/tutup/durasi dengan tombol ± (langkah 15 menit), atur prasyarat
  (urutan wajib), hapus destinasi, lalu jalankan visualisasi / perbandingan.
- **Visualisasi** — animasi trace solver: kunjungan (biru), penolakan karena jam tutup
  (merah), prasyarat belum lunas (ungu), Forward Checking gagal (kuning), pangkas
  Branch & Bound (abu-abu), dan solusi terbaik (hijau). Panel kanan menampilkan
  statistik pencarian live, solusi terbaik sejauh ini, log langkah, dan tabel rute akhir
  (atau diagnosa penyebab bila tidak ada rute).
  Kontrol: `Spasi` jeda/lanjut, `→` satu langkah, `↑/↓` kecepatan ×2 atau ÷2,
  `End` ke akhir, `R` ulangi, `Esc` menu. Tombol objektif mengganti waktu selesai ↔ jarak.
- **Perbandingan** — dua kolom berdampingan: rute optimal menurut objektif **waktu selesai**
  vs objektif **jarak tempuh**, lengkap dengan statistik CSP dan pembanding **brute force**
  (jumlah permutasi & waktu), untuk bahan laporan.

## Model & algoritma (ringkas)

- Variabel: urutan kunjungan destinasi; domain: destinasi yang belum dikunjungi.
- Constraint: AllDifferent (tiap destinasi sekali), jam tutup (`selesai <= close`),
  rantai waktu (tunggu bila tiba sebelum buka), prasyarat (`prereq` dikunjungi lebih dulu).
- Objektif: `time` = minimalkan waktu selesai kunjungan terakhir (default);
  `distance` = minimalkan total jarak tempuh.
- Pencarian: Backtracking + EDF (coba jam tutup paling awal) + Forward Checking
  (domain wipeout sisa destinasi) + Branch & Bound (batas bawah waktu atau jarak).
- Terbukti benar: `test_solver.py` membandingkan hasil solver dengan brute force pada
  ratusan kasus acak (waktu, jarak, dan prasyarat), semua cocok.

Detail antarmuka: lihat `API.md`.

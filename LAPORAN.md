# Laporan Proyek — RouteEase

**Visualisasi CSP untuk Rute Wisata Terbatas Waktu dan Urutan (TSPTW / SOP)**

Mata kuliah Konsep Kecerdasan Artifisial — Final Project

---

## 1. Ringkasan

RouteEase adalah aplikasi visualisasi algoritma *Constraint Satisfaction Problem* (CSP)
untuk masalah **rute wisata dalam satu hari**. Pengguna menyusun destinasi, jam
buka-tutup, durasi kunjungan, dan batasan urutan kunjungan (prasyarat) di atas peta,
lalu melihat **animasi langkah-demi-langkah** algoritma pencarian menemukan rute
terbaik. Selain animasi, tersedia mode **perbandingan** antara dua fungsi objektif
(waktu selesai vs. jarak tempuh) dan antara solver CSP dengan brute force.

Aplikasi ini **bukan game**: fokusnya adalah pemahaman mekanisme CSP — bagaimana
constraint memangkas ruang pencarian — lewat visualisasi interaktif dengan aset
ilustrasi.

## 2. Latar belakang dan rumusan masalah

TSP (Traveling Salesman Problem) murni adalah masalah optimasi: semua permutasi kota
merupakan solusi yang sah, sehingga CSP murni tidak punya constraint untuk dipotong.
Agar CSP benar-benar bekerja, ditambahkan constraint nyata:

- **Jendela waktu** (TSP with Time Windows / TSPTW): tiap destinasi hanya boleh
  dikunjungi pada jam buka–tutup tertentu.
- **Batasan urutan wajib** / prasyarat (Sequential Ordering Problem / SOP): misalnya
  "Makan Siang harus setelah Taman Kota".

Keputusan desain yang diambil:

| Aspek | Keputusan |
|---|---|
| Bentuk tur | Tur terbuka (tidak kembali ke titik awal) |
| Kunjungan | Semua destinasi wajib dikunjungi tepat sekali (AllDifferent) |
| Objektif utama | Minimalkan **waktu selesai** kunjungan terakhir |
| Objektif pembanding | Minimalkan **total jarak tempuh** |
| Kecepatan | Konstan (default 30 km/jam), jarak jalan = jarak lurus × `road_factor` (1,3) |
| Waktu tempuh | `ceil(jarak_jalan / kecepatan × 60)` menit |

Alasan memilih waktu selesai sebagai objektif utama: waktu hanya bisa maju, sehingga
nilai waktu saat ini menjadi batas bawah yang sah untuk Branch & Bound — pruning
sederhana dan sangat efektif. Objektif jarak tetap diimplementasikan agar perbedaan
keduanya dapat didemonstrasikan (lihat §6.3).

## 3. Model CSP

- **Variabel**: urutan kunjungan destinasi `x[0..n-1]` dan waktu mulai kunjungan.
- **Domain**: destinasi yang belum dikunjungi; waktu dalam `[open, close]`.
- **Constraint**:
  1. **AllDifferent** — tiap destinasi dikunjungi tepat satu kali.
  2. **Rantai waktu** — `tiba = selesai_sebelumnya + waktu_tempuh`;
     `mulai = max(tiba, open)` (menunggu bila tiba sebelum buka);
     `selesai = mulai + durasi`.
  3. **Jam tutup** — `selesai <= close` (harus selesai, bukan cuma tiba).
  4. **Prasyarat** — bila P adalah prasyarat Q, P harus sudah dikunjungi sebelum Q.
- **Fungsi objektif** — `time`: `selesai` kunjungan terakhir; `distance`: total jarak.
- **Kelayakan model** — nama ganda, prasyarat tak dikenal/siklus, durasi ≤ 0, waktu
  negatif ditolak lebih awal dengan pesan yang jelas.

## 4. Algoritma

Solver (`logic.py`) memakai **CSP Backtracking + EDF + Forward Checking + Branch &
Bound**:

1. **Backtracking DFS** memilih destinasi berikutnya satu per satu.
2. **EDF (Earliest Deadline First)** — urutan nilai: coba destinasi dengan jam tutup
   paling awal lebih dulu. Solusi awal cepat ditemukan sehingga batas B&B cepat mengecil.
3. **Cek prasyarat** — kandidat yang prasyaratnya belum dikunjungi ditolak
   (`pruned_precedence`).
4. **Cek jam tutup** — kandidat yang selesainya melewati jam tutup ditolak
   (`pruned_violation`).
5. **Forward Checking (domain wipeout)** — setelah memilih `j`, tiap destinasi sisa `k`
   dicek apakah masih mungkin dikunjungi langsung dari `j`. Karena waktu hanya maju dan
   waktu tempuh memenuhi pertidaksamaan segitiga (jarak Euclidean × faktor, lalu `ceil`
   yang mempertahankan pertidaksamaan segitiga), pergi langsung adalah jalan tercepat;
   jika langsung pun tidak mungkin, `k` tidak akan pernah bisa dikunjungi di cabang ini
   → pangkas (`pruned_fc`).
6. **Branch & Bound** — pangkas bila batas bawah ≥ solusi terbaik:
   - Objektif waktu: `lb = max(t + Σ durasi sisa, max_j earliest_j)`.
   - Objektif jarak: jumlahkan **sisi masuk termurah** untuk tiap destinasi sisa
     (dari titik sekarang atau dari destinasi sisa lain) — batas bawah sah yang murah.
7. **Diagnosa kegagalan** — bila tidak ada solusi, sistem melaporkan destinasi penyebab
   secara spesifik (durasi > jendela, mustahil dari titik awal, atau destinasi yang
   paling sering melanggar jam tutup).

Setiap langkah merekam **trace** `(kind, path, node, extra)` untuk animasi:
`expand`, `violate`, `precedence`, `fc`, `bb`, `solution`.

**Kompleksitas**: kasus terburuk `O(n!)`, tetapi pruning constraint membuat kasus praktis
sangat cepat. Pada skenario contoh 5–7 destinasi, solver selesai dalam hitungan
milidetik (lihat §6).

## 5. Implementasi

| File | Isi |
|---|---|
| `logic.py` | Model (`Destination`, `Problem`, `Scenario`), validasi, solver CSP, diagnosa, brute force, pemuat JSON |
| `main.py` | Aplikasi pygame: Menu, Editor, Visualisasi, Perbandingan, `--selftest` |
| `data/sample_scenarios.json` | 6 skenario contoh |
| `assets/` | Peta ilustrasi + 13 ikon medallion 256×256 + `asset_sheet.png` + `README.md` (brief desain) |
| `tools/make_assets.py` | Generator ilustrasi aset (pygame, supersample) |
| `demo_cli.py` | Demo solver di terminal |
| `test_solver.py` | Uji kebenaran solver vs brute force + kasus tepi + skenario |
| `test_ui.py` | Uji antarmuka tanpa jendela (event sintetis) |
| `API.md` | Kontrak antarmuka logic ⇄ pygame |

### Aplikasi pygame

- **Menu**: 6 kartu skenario dengan deskripsi, badge jumlah destinasi/urutan wajib,
  tombol Visualisasi, Bandingkan, Edit; kartu juga bisa diklik langsung.
- **Editor**: klik peta menambah destinasi, seret untuk memindah, tombol ± untuk jam
  buka/tutup/durasi (langkah 15 menit), toggle prasyarat (ditampilkan sebagai garis
  putus-putus ungu), hapus destinasi (prasyarat yang menunjuk destinasi terhapus ikut
  dibersihkan), validasi model langsung, hingga 10 destinasi.
- **Visualisasi**: animasi trace dengan warna per jenis langkah (biru kunjungan,
  merah jam tutup, ungu prasyarat, kuning FC, abu-abu B&B, hijau solusi terbaik),
  statistik live, progress bar, log langkah, tabel rute akhir/diagnosa. Kontrol:
  Spasi (jeda/lanjut), → (per langkah), ↑/↓ (kecepatan ×2/÷2), End (ke akhir),
  R (ulangi), Esc (menu). Tombol objektif mengganti waktu ↔ jarak.
- **Perbandingan**: dua kolom peta mini (waktu vs jarak), rute lengkap, selesai,
  total waktu/jarak, statistik CSP, dan pembanding brute force (jumlah permutasi & waktu).

### Aset ilustrasi

Aset dibuat sebagai mockup berkualitas lewat `tools/make_assets.py`: ikon berbentuk
medallion bundar dengan ilustrasi flat (museum, taman, masjid, pasar, pantai, kuliner,
galeri, kafe, stasiun, viewpoint, mall, pin, hotel), cincin gradien sesuai kategori,
dan peta kota pastel (sungai, jembatan, jalan, taman, blok bangunan). Tim desain dapat
menimpa file PNG dengan nama sama; kategori baru cukup menambah satu baris `ICON_RULES`.

## 6. Hasil pengujian

### 6.1 Kebenaran solver vs brute force

`python test_solver.py` — semua LULUS:

| Uji | Jumlah kasus | Hasil |
|---|---|---|
| Acak objektif waktu (n = 1–7) | 300 | 180 feasible, 120 infeasible — semua cocok dengan brute force |
| Acak objektif jarak | 150 | 99 feasible, 51 infeasible — semua cocok |
| Acak dengan prasyarat (kedua objektif) | 150 × 2 | 66 feasible, 84 infeasible — semua cocok + urutan prasyarat diverifikasi |
| Kasus tepi | — | rute kosong, model tidak valid (nama ganda, prasyarat siklus/tak dikenal/diri sendiri, durasi ≤ 0), diagnosa, trace terpotong, timeout, roundtrip JSON, format jam |
| Skenario contoh | 6 × 2 objektif | cocok dengan brute force |

### 6.2 Statistik pencarian skenario contoh (objektif waktu)

| Skenario | n | Feasible | Simpul | B&B | FC | Prasyarat | Pelanggaran |
|---|---|---|---|---|---|---|---|
| Kota Lama Santai | 6 | ya | 510 | 222 | 211 | 0 | 0 |
| Rute Wajib Urut | 6 | ya | 92 | 34 | 14 | 45 | 0 |
| Jendela Ketat | 7 | ya | 8 | 0 | 21 | 0 | 0 |
| Sore Santai | 5 | ya | 12 | 6 | 4 | 0 | 0 |
| Mustahil (Jendela Terlalu Pendek) | 4 | tidak | 1 | 0 | 3 | 0 | 1 |
| Mustahil (Bentrok Berdua) | 3 | tidak | 1 | 0 | 3 | 0 | 0 |

Terlihat constraint yang lebih ketat (jendela sempit, prasyarat) justru membuat
pencarian jauh lebih cepat karena pruning bekerja lebih awal.

### 6.3 Perbandingan objektif: waktu selesai vs jarak

Skenario "Sore Santai" (Galeri Seni baru buka pukul 13:00):

| Objektif | Rute | Selesai | Jarak | Simpul |
|---|---|---|---|---|
| Waktu selesai | Taman Kota → Masjid Agung → Museum Sejarah → Galeri Seni → Alun-alun | **15:45** | 62,8 km | 12 |
| Jarak tempuh | Taman Kota → Masjid Agung → Galeri Seni → Museum Sejarah → Alun-alun | 16:26 | **59,3 km** | 28 |

Rute terpendek menunggu 131 menit di Galeri Seni, sehingga selesai 41 menit lebih
lambat. Ini menunjukkan objektif jarak dan waktu selesai memang berbeda.

### 6.4 Diagnosa skenario mustahil

- **Mustahil (Jendela Terlalu Pendek)**: "Galeri Malam: Durasi kunjungan 1 j 30 m lebih
  panjang dari jendela buka-tutup (22:00–23:00)."
- **Mustahil (Bentrok Berdua)**: masing-masing Pasar bisa dikunjungi sendiri-sendiri,
  tetapi tidak berdua; diagnosa menyebut Pasar Timur/Pasar Barat sebagai penyebab.

### 6.5 Uji antarmuka

- `python main.py --selftest --save` → semua layar (Menu, Visualisasi semua skenario,
  Editor, Perbandingan, skenario kosong) render tanpa error; memeriksa kelengkapan aset.
- `python test_ui.py` → navigasi berbasis klik hotspot dan keyboard diuji otomatis
  (tambah/seret/hapus destinasi, prasyarat, ganti objektif, skenario kosong) — LULUS.

## 7. Keterbatasan

- Forward Checking bersifat individual (satu per satu), belum pairwise; masih sah tetapi
  tidak memangkas konflik antar dua destinasi sisa secara dini.
- Urutan nilai EDF statis (tidak memakai MRV eksplisit karena model berbasis posisi).
- Brute force dibatasi n ≤ 9 (di aplikasi n ≤ 8) dan aplikasi memakai `time_limit`.
- Editor dibatasi 10 destinasi; antarmuka berukuran tetap 1280×720.
- Kecepatan kendaraan dan `road_factor` konstan (belum per segmen/tergantung waktu).

## 8. Kesimpulan dan saran pengembangan

RouteEase menunjukkan bahwa CSP + propagasi constraint (Forward Checking) + Branch &
Bound mampu menyelesaikan TSPTW/SOP kecil secara eksak dengan sangat cepat, dan bahwa
constraint yang lebih ketat memperkuat pruning. Visualisasi trace membuat mekanisme
pemangkasan mudah dipahami.

Saran pengembangan: *arc consistency* / pairwise propagation, MRV untuk formulasi
berbasis domain, mode relaksasi "kunjungi sebanyak mungkin" (Orienteering Problem),
perbandingan dengan metaheuristik (GA/ACO), kecepatan per segmen, dan impor/ekspor
skenario dari editor.

## 9. Referensi

- Pesant, G., Gendreau, M., Potvin, J.-Y., & Rousseau, J.-M. (1998). *An Exact
  Constraint Logic Programming Algorithm for the Traveling Salesman Problem with Time
  Windows*. Transportation Science, 32(1), 12–29.
- Focacci, F., Lodi, A., & Milano, M. (2002). *A Hybrid Exact Algorithm for the TSPTW*.
  INFORMS Journal on Computing, 14(4), 403–417.
- da Silva, R. F., & Urrutia, S. — *TSPTW: Approaches & Additional Resources*, UFMG
  (kumpulan paper & benchmark TSPTW).
- Dokumentasi pygame: https://www.pygame.org/docs/

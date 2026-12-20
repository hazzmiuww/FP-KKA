# Tutorial Menjalankan RouteEase

Panduan langkah demi langkah untuk menjalankan aplikasi, memakai fiturnya, menguji,
dan mengganti aset. Semua perintah dijalankan dari folder proyek (folder yang berisi
`main.py`).

---

## 1. Kebutuhan

- **Python 3.10+** (diuji pada Python 3.11.9).
- **pygame** (diuji pada pygame 2.6.1 / pygame-ce 2.5.8).
- Tidak ada dependensi lain. `logic.py`, `test_solver.py`, dan `demo_cli.py` tidak
  butuh pygame.

Cek versi Python:

```powershell
python --version
```

## 2. Instalasi

```powershell
python -m pip install pygame
```

Jika memakai lingkungan virtual (disarankan):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install pygame
```

## 3. Menjalankan aplikasi

```powershell
python main.py
```

Jendela aplikasi 1280×720 akan terbuka di layar **Menu**.

> Tidak punya layar / hanya ingin menguji? Jalankan
> `python main.py --selftest` — semua layar dirender tanpa jendela dan diperiksa.
> Tambahkan `--save` untuk memperbarui gambar di folder `screenshots/`.

## 4. Panduan layar

### 4.1 Menu

- 6 kartu skenario contoh:
  1. **Kota Lama Santai** — dasar TSPTW, jendela longgar, tanpa prasyarat.
  2. **Rute Wajib Urut** — contoh prasyarat (SOP).
  3. **Jendela Ketat** — jam sempit, Forward Checking bekerja keras.
  4. **Sore Santai (Jarak vs Waktu)** — rute optimal waktu dan jarak berbeda.
  5. **Mustahil (Jendela Terlalu Pendek)** — durasi lebih panjang dari jendela.
  6. **Mustahil (Bentrok Berdua)** — dua tempat bentrok waktu.
- Klik **kartu** atau tombol **Visualisasi** untuk masuk animasi; **Bandingkan** untuk
  mode perbandingan; **Edit** untuk membuka di editor.
- Tombol hijau **Buat Skenario Sendiri** membuka editor dengan contoh awal.

### 4.2 Layar Visualisasi

Yang terlihat di peta:

| Tampilan | Arti |
|---|---|
| Garis biru | rute yang sedang dieksplorasi solver |
| Garis hijau tebal | rute solusi terbaik sejauh ini |
| Garis putus-putus merah | destinasi ditolak karena lewat jam tutup |
| Garis putus-putus ungu | destinasi ditolak karena prasyarat belum dikunjungi |
| Garis putus-putus kuning + cincin kuning | percobaan Forward Checking gagal; cincin menandai destinasi sisa yang tak akan sempat |
| Cincin abu-abu | cabang dipangkas Branch & Bound |
| Lingkaran nomor di ikon | urutan kunjungan pada rute yang sedang dieksplorasi |

Panel kanan menampilkan statistik live (simpul dikunjungi, pangkas B&B, FC, prasyarat,
pelanggaran jam, jumlah solusi), solusi terbaik sejauh ini, log langkah, dan setelah
selesai: tabel rute akhir **atau** daftar penyebab bila tidak ada rute valid.

Kontrol:

| Tombol | Fungsi |
|---|---|
| `Spasi` | jeda / lanjut (atau ulangi bila sudah selesai) |
| `→` (panah kanan) | maju satu langkah (otomatis jeda) |
| `↑` / `↓` | kecepatan animasi ×2 / ÷2 |
| `End` | lompat ke hasil akhir |
| `R` | ulangi animasi dari awal |
| `Esc` | kembali ke menu kapan saja |

Tombol top bar: **Objektif** (ganti Waktu Selesai ↔ Jarak Tempuh), **Bandingkan**,
**Editor**, **Menu**. Arahkan kursor ke ikon destinasi untuk melihat tooltip
(jam buka-tutup, durasi, prasyarat).

### 4.3 Layar Editor — membuat skenario sendiri

1. Klik area peta yang kosong → destinasi baru ditambahkan di titik itu (nama otomatis
   `Dest 1`, `Dest 2`, …).
2. **Seret** ikon destinasi (atau ikon hotel) untuk memindahkannya.
3. Klik destinasi di peta atau di daftar panel kanan untuk memilihnya.
4. Atur pada panel kanan:
   - **Jam Buka** dan **Jam Tutup** dengan tombol `-` / `+` (langkah 15 menit),
   - **Durasi** kunjungan dengan `-` / `+`,
   - **Prasyarat** (urutan wajib): klik nama destinasi lain untuk menandai bahwa
     destinasi itu harus dikunjungi **sebelum** destinasi terpilih. Prasyarat aktif
     berwarna ungu dan digambar sebagai garis putus-putus ungu di peta.
   - **Hapus Destinasi** (atau tombol `Delete`).
5. **Berangkat** (jam mulai di titik awal) diatur pada bagian "Titik Awal".
6. Bila ada kesalahan model (prasyarat siklus, durasi ≤ 0, dll.) pesan merah muncul di
   bawah panel dan tombol jalankan diblokir sampai diperbaiki.
7. Klik **Visualisasi** atau **Bandingkan** di top bar. Kembali dengan `Esc`/tombol Menu.
   (Belum ada penyimpanan ke file; skenario hilang bila kembali ke menu. Untuk
   menyimpan permanen, tambahkan ke `data/sample_scenarios.json` seperti §5.)

Catatan: semua destinasi wajib dikunjungi. Bila ada yang tidak mungkin masuk jadwal,
hasilnya **tidak ada rute valid** — itu jawaban sah, dan panel hasil menjelaskan
destinasi penyebabnya.

### 4.4 Layar Perbandingan

Dua kolom berdampingan: **Waktu Selesai** (biru) dan **Jarak Tempuh** (oranye).
Tiap kolom berisi peta mini rute (nomor = urutan kunjungan), rute lengkap, waktu
selesai, total waktu, total jarak, statistik CSP, dan baris **brute force**
(jumlah permutasi yang dicoba + waktunya) untuk n ≤ 8. Judul di tengah atas
memberi tahu apakah kedua objektif menghasilkan rute yang sama atau berbeda.
Tombol **Lihat Visualisasi** menjalankan animasi dengan objektif kolom tersebut.

## 5. Menambah skenario contoh (JSON)

Edit `data/sample_scenarios.json`, tambahkan objek ke list `"scenarios"`:

```json
{
  "name": "Contoh Baru",
  "description": "Keterangan singkat skenario.",
  "world": [28, 20],
  "start": {"name": "Hotel", "x": 3, "y": 16},
  "depart": "08:00",
  "speed_kmh": 30.0,
  "road_factor": 1.3,
  "destinations": [
    {"name": "Museum Sejarah", "x": 14, "y": 5, "open": "09:00", "close": "16:00", "duration": 90},
    {"name": "Makan Siang", "x": 15, "y": 13, "open": "11:00", "close": "14:00", "duration": 60,
     "prereq": ["Museum Sejarah"]}
  ]
}
```

- `world` = ukuran peta dalam km (koordinat x ∈ [0, lebar], y ∈ [0, tinggi]).
- Waktu format `"HH:MM"`; `duration` dalam menit.
- `prereq` opsional: nama-nama destinasi yang wajib dikunjungi lebih dulu.
- `speed_kmh` dan `road_factor` opsional (default 30 dan 1,3).

Skenario baru langsung muncul di Menu. Cek cepat lewat terminal:

```powershell
python demo_cli.py
python demo_cli.py 0          # skenario ke-0, kedua objektif
python demo_cli.py 0 time     # hanya objektif waktu selesai
python demo_cli.py 0 distance # hanya objektif jarak
```

## 6. Menjalankan pengujian

```powershell
python test_solver.py        # solver vs brute force + kasus tepi + skenario -> SEMUA TES LULUS
python test_ui.py            # uji antarmuka tanpa jendela -> UI TEST LULUS
python main.py --selftest    # render semua layar tanpa jendela
```

Keluaran yang benar:

- `test_solver.py` diakhiri `SEMUA TES LULUS`.
- `test_ui.py` mencetak `UI TEST LULUS`.
- `main.py --selftest` mencetak `selftest OK: 6 skenario, semua layar render tanpa error`.

## 7. Mengganti atau menambah aset

- Aset ada di `assets/`: `map_bg.png` (1400×1000) dan 13 ikon `icon_*.png` (256×256,
  transparan). Pratinjau: `assets/asset_sheet.png`. Brief lengkap: `assets/README.md`.
- Untuk mengganti: timpa file PNG dengan **nama yang sama** — tidak perlu mengubah kode.
- Ikon dipilih dari kata kunci nama destinasi sesuai `ICON_RULES` di `main.py`
  (mis. mengandung "museum" → `icon_museum.png`, "kopi"/"kafe" → `icon_cafe.png`,
  lainnya → `icon_pin.png`).
- Menambah kategori: taruh `icon_<nama>.png` di `assets/` lalu tambah satu baris
  `("<kata kunci>", "icon_<nama>.png")` ke `ICON_RULES` di `main.py`.
- Regenerasi ilustrasi mockup + lembar pratinjau:

```powershell
python tools/make_assets.py
```

- Setelah mengganti aset, perbarui screenshot dokumentasi bila perlu:

```powershell
python main.py --selftest --save
```

## 8. Memakai `logic.py` di kode lain

```python
from logic import Destination, Problem, solve, fmt, to_min

p = Problem(
    start_name="Hotel", start_x=3, start_y=16, depart=to_min("08:00"),
    destinations=[
        Destination("Museum", 14, 5, to_min("09:00"), to_min("16:00"), 90),
        Destination("Taman", 20, 12, to_min("08:00"), to_min("18:00"), 60, prereq=("Museum",)),
    ],
)
r = solve(p)                       # objektif waktu selesai
r = solve(p, objective="distance") # objektif jarak
if r.feasible:
    print(" -> ".join(s.name for s in r.stops), "selesai", fmt(r.finish))
else:
    print(r.failures)
```

Detail lengkap (field `SolveResult`, arti tiap jenis `trace`, statistik) ada di
`API.md`.

## 9. Troubleshooting

| Gejala | Penyebab & solusi |
|---|---|
| `ModuleNotFoundError: No module named 'pygame'` | Jalankan `python -m pip install pygame` dengan Python yang sama dengan `python` di PATH. |
| Aplikasi tidak muncul / error video driver | Jalankan di desktop biasa. Untuk server/CI gunakan `python main.py --selftest`. |
| Ikon digambar sebagai lingkaran biru | File PNG di `assets/` hilang/namanya berubah. Kembalikan nama file atau jalankan `python tools/make_assets.py`. |
| "TIDAK ADA RUTE VALID" | Bukan bug — constraint tidak terpenuhi. Baca daftar penyebab di panel: durasi > jendela, terlalu jauh dari titik awal, atau bentrok antar destinasi. |
| "batas waktu tercapai - hasil mungkin belum optimal" | Solver melewati `time_limit` (default 15 detik) untuk kasus besar; hasil yang tampil adalah yang terbaik sejauh itu. Kurangi destinasi atau perketat jendela. |
| `trace terpotong` | Jumlah langkah > `max_trace` (40000); animasi berhenti di event terakhir yang terekam, tabel hasil akhir tetap benar. |
| Prasyarat membuat pesan "Prasyarat membentuk siklus" | Mis. A setelah B dan B setelah A. Hapus salah satu prasyarat. |
| Font tampak kotak (□) | Font sistem tidak ditemukan; pygame memakai font bawaan. Instal/aktifkan Segoe UI atau Arial, atau ganti argumen `SysFont` di `main.py` (`App.font`). |
| `python` di PowerShell tidak dikenali | Coba `py main.py` atau pastikan folder Python ada di PATH saat instalasi. |

## 10. Struktur folder

```
logic.py                     model + solver CSP + brute force + skenario
main.py                      aplikasi pygame (Menu, Editor, Visualisasi, Perbandingan)
demo_cli.py                  demo solver di terminal
test_solver.py               uji solver vs brute force
test_ui.py                   uji antarmuka tanpa jendela
API.md                       dokumentasi antarmuka logic
LAPORAN.md                   laporan proyek
TUTORIAL.md                  tutorial ini
data/sample_scenarios.json   6 skenario contoh
assets/                      peta, 13 ikon, asset_sheet.png, README.md (brief desain)
tools/make_assets.py         generator ilustrasi aset
screenshots/                 hasil render selftest
```

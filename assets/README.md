# Aset RouteEase — Ilustrasi Mockup untuk Tim Desain

Folder ini berisi **ilustrasi mockup** RouteEase yang sudah layak dipakai, dibuat oleh
`tools/make_assets.py`. Gaya: medallion bundar dengan ilustrasi flat di dalamnya,
cincin gradien berwarna sesuai kategori, dan bayangan lembut di luar lingkaran.

Lihat `asset_sheet.png` untuk pratinjau semua aset sekaligus (ukuran besar + tampilan
46 px dan 34 px), dan folder `screenshots/` untuk aset di dalam aplikasi
(`menu.png`, `viz_0_mid.png`, `viz_3_mid.png`, `editor.png`, `compare_0.png`, `compare_3.png`).

## Daftar file

| File | Ukuran | Kategori (kata kunci nama destinasi) | Isi ilustrasi |
|---|---|---|---|
| `map_bg.png` | 1400×1000 px (rasio 14:10 = dunia 28×20 km) | latar peta | peta kota pastel: sungai + jembatan, jalan utama/sekunder, taman & pepohonan, blok bangunan, landmark halus |
| `icon_museum.png` | 256×256 px, transparan | "museum" | gedung klasik bertiang, pedimen terakota, tangga |
| `icon_park.png` | 256×256 px | "taman", "kebun" | bukit hijau, pohon besar & kecil, jalan setapak, bunga |
| `icon_mosque.png` | 256×256 px | "masjid" | kubah biru, dua menara, pintu lengkung |
| `icon_market.png` | 256×256 px | "pasar", "toko" | tenda garis merah-putih, meja, kotak buah, lampion |
| `icon_beach.png` | 256×256 px | "pantai" | laut, matahari, pulau pasir, pohon kelapa, payung |
| `icon_food.png` | 256×256 px | "makan", "kuliner" | semangkuk mie dengan topping, sumpit, uap |
| `icon_gallery.png` | 256×256 px | "galeri" | dinding lavender, dua lukisan berbingkai, lampu sorot |
| `icon_pin.png` | 256×256 px | destinasi lain (default) | pin lokasi besar dengan jalur titik |
| `icon_hotel.png` | 256×256 px | titik awal (hotel) | gedung hotel merah muda, jendela menyala, kanopi pintu |
| `icon_cafe.png` | 256×256 px | "kopi", "kafe", "cafe" | cangkir kopi beruap, tatakan, biji kopi |
| `icon_station.png` | 256×256 px | "stasiun" | kereta merah tampak depan di atas rel |
| `icon_viewpoint.png` | 256×256 px | "bukit", "puncak", "viewpoint" | matahari terbenam di balik gunung, pohon pinus, bendera puncak |
| `icon_mall.png` | 256×256 px | "mall", "belanja" | gedung kaca dengan kanopi biru dan kantong belanja |
| `asset_sheet.png` | 1200×916 px | pratinjau semua aset (bukan dipakai aplikasi) | — |

Tampilan di aplikasi: ikon destinasi 46 px di peta utama dan 34 px di peta
perbandingan; ikon hotel 50 px / 36 px. Karena itu ilustrasi dibuat dengan bentuk
besar dan kontras kuat — detail kecil tidak akan terbaca.

## Aturan teknis (wajib diikuti saat mengganti aset)

1. **Nama file sama persis.** Aplikasi memuat berdasarkan nama di atas; kalau nama berubah,
   ikon tidak muncul (aplikasi memakai lingkaran biru polos sebagai fallback).
2. **Ikon: PNG transparan, kotak.** Disarankan 256×256 (atau kelipatannya). Aplikasi
   mengecilkannya dengan smoothscale ke 46 px / 34 px; detail lebih kecil dari ~8% lebar
   kanvas akan hilang.
3. **Ikon tampil apa adanya di tengah koordinat**, dan aplikasi menggambar cincin sorotan
   di luar ikon (radius ± 32 px pada ukuran tampil 46 px). Karena itu ikon mockup berupa
   medallion bundar dengan margin transparan di sudut — pertahankan bentuk bundar dan
   sisakan margin ~8% supaya cincin tidak bertabrakan dengan ilustrasi.
4. **Jangan menaruh teks nama destinasi di dalam ikon** — nama digambar aplikasi lewat
   tooltip, daftar editor, dan badge nomor urut.
5. **Kontras dengan peta terang.** `map_bg.png` bernuansa hijau/krem pucat; ikon memakai
   warna jenuh + cincin gelap supaya menonjol. Pertahankan prinsip itu.
6. **`map_bg.png`:** rasio 14:10, resolusi minimal 1400×1000, warna pastel rendah kontras
   (garis rute biru/hijau dan ikon 46 px digambar di atasnya). Untuk dunia dengan rasio
   lain, peta diregangkan mengikuti `world` di JSON skenario — jaga komposisi aman di tengah.

## Kategori ikon & pemetaan nama

Pemetaan kata kunci → file ikon ada di `main.py`, konstanta `ICON_RULES`
(dicocokkan case-insensitive dengan nama destinasi, urutan atas menang):

```python
ICON_RULES = [
    ("museum", "icon_museum.png"),
    ("taman", "icon_park.png"), ("kebun", "icon_park.png"),
    ("masjid", "icon_mosque.png"),
    ("pasar", "icon_market.png"), ("toko", "icon_market.png"),
    ("pantai", "icon_beach.png"),
    ("makan", "icon_food.png"), ("kuliner", "icon_food.png"),
    ("kopi", "icon_cafe.png"), ("kafe", "icon_cafe.png"), ("cafe", "icon_cafe.png"),
    ("galeri", "icon_gallery.png"),
    ("stasiun", "icon_station.png"),
    ("mall", "icon_mall.png"), ("belanja", "icon_mall.png"),
    ("bukit", "icon_viewpoint.png"), ("puncak", "icon_viewpoint.png"),
    ("viewpoint", "icon_viewpoint.png"),
]
```

Tambahan kategori baru: cukup tambah file `icon_<nama>.png` di folder ini dan satu baris
di `ICON_RULES`.

## Cara kerja

- Tim desain cukup **menimpa file PNG** di folder `assets/` dengan nama sama. Tidak perlu
  mengubah kode.
- Jalankan `python tools/make_assets.py` untuk membuat ulang semua ilustrasi mockup +
  `asset_sheet.png` (butuh pygame; tanpa jendela).
- Setelah mengganti aset, cek tampilan dengan `python main.py` (atau
  `python main.py --selftest --save` untuk memperbarui folder `screenshots/`).

## Ide pengembangan untuk pemegang aset

- Menaikkan kualitas ilustrasi ke gaya yang lebih khas (misal isometric atau hand-drawn)
  sambil mempertahankan bentuk medallion dan palet per kategori.
- Varian state opsional: versi redup/abu-abu untuk destinasi yang sudah dilewati atau tidak
  bisa dikunjungi (saat ini state disampaikan lewat cincin warna dan nomor urut).
- `map_bg.png` bertema kota wisata lokal (landmark, nama jalan halus) dengan kontras rendah.
- Kategori tambahan: taman bermain, pusat oleh-oleh, pantai, viewpoint, stasiun, kafe.

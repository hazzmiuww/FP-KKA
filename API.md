# API Logic RouteEase (untuk tim Pygame)

```python
from logic import (Destination, Problem, Scenario, solve, brute_force_solve,
                   compare_objectives, load_scenarios, build_stops, fmt, fmt_duration, to_min)
```

Semua waktu = **menit sejak 00:00** (08:30 -> 510). Koordinat dalam km.

## Input

```python
d = Destination(name="Museum A", x=14, y=5, open=to_min("09:00"), close=to_min("16:00"),
                duration=120, prereq=("Taman Kota",))   # prereq opsional: nama destinasi yang wajib dikunjungi lebih dulu
p = Problem(start_name="Hotel", start_x=3, start_y=16, depart=to_min("08:00"),
            destinations=[d, ...], speed_kmh=30.0, road_factor=1.3)   # road_factor default 1.3
result = solve(p)                                              # objektif waktu selesai
result = solve(p, objective="distance", time_limit=15.0, max_trace=40000)
```

`load_scenarios(path)` -> list `Scenario(name, world=(w,h), problem, description)` dari JSON
(format: lihat `data/sample_scenarios.json`; field opsional skenario: `description`,
`speed_kmh`, `road_factor`; field opsional destinasi: `prereq` = list nama destinasi).
`scenario_to_dict(sc)` kebalikannya.

`p.validate()` -> list pesan kesalahan struktur model (nama ganda, prasyarat tak dikenal /
siklus, durasi <= 0, kecepatan <= 0). `solve()` memanggil ini lebih dulu; bila ada error,
hasilnya `feasible=False` dengan `failures=[("Model", pesan), ...]`.

`brute_force_solve(p, objective="time"|"distance")` -> `SolveResult` (semua permutasi, n <= 9).
`compare_objectives(p, time_limit=15.0)` -> `(hasil_time, hasil_distance)`.

## Output: `SolveResult`

| field | arti |
|---|---|
| `feasible` | True bila ada rute valid |
| `objective` | `"time"` atau `"distance"` |
| `order` | urutan indeks destinasi (0-based, sesuai `p.destinations`) |
| `stops` | list `Stop(index, name, arrive, start, finish, wait, travel, distance)` |
| `finish` | waktu selesai (menit sejak 00:00); `None` bila infeasible |
| `total_time` | `finish - depart` (menit) |
| `total_distance` | km (termasuk `road_factor`) |
| `failures` | bila gagal: list `(nama_destinasi, alasan)`; atau `("Model", pesan)` |
| `nodes`, `pruned_bb`, `pruned_fc`, `pruned_precedence`, `pruned_violation`, `elapsed` | statistik pencarian |
| `timed_out` | True bila batas waktu tercapai (hasil = terbaik sementara) |
| `trace`, `trace_truncated` | jejak pencarian untuk animasi (di bawah); terpotong bila > `max_trace` |

Rute kosong (`destinations=[]`) dianggap sah: `feasible=True`, `finish=depart`, `order=[]`.

Format waktu untuk ditampilkan: `fmt(510) -> "08:30"` (jam >= 24 tampil "24:15", tidak dibungkus),
`fmt_duration(135) -> "2 j 15 m"`.

## Trace (untuk visualisasi pencarian)

Tiap elemen `(kind, path, node, extra)`.
`path` = tuple indeks destinasi yang **sudah dikunjungi** (tidak termasuk `node`/`extra`).

| kind | arti | node | extra |
|---|---|---|---|
| `expand` | masuk ke destinasi `node`; sekarang dikunjungi | indeks | waktu selesai (menit) |
| `violate` | `node` dicoba tapi selesai lewat jam tutup -> dilewati | indeks | `None` |
| `precedence` | `node` dicoba tapi prasyaratnya belum dikunjungi -> dilewati | indeks | `None` |
| `fc` | `node` adalah destinasi sisa yang menyebabkan Forward Checking gagal setelah mencoba `extra` | indeks (culprit) | indeks yang dicoba |
| `bb` | Branch & Bound memangkas cabang ini | `None` | `None` |
| `solution` | solusi lengkap lebih baik ditemukan | `None` | nilai objektif (`finish` menit atau jarak km) |

Catatan: untuk `violate`/`precedence`/`fc`, `path` tetap rute yang sudah dikunjungi; animasi
bisa menggambar garis putus-putus dari `path[-1]` (atau titik awal) ke destinasi yang dicoba.

## Aturan model
- Kunjungan harus **selesai** <= jam tutup. Tiba < buka -> menunggu sampai buka.
- Rute terbuka (tidak kembali ke titik awal), tiap destinasi tepat sekali (AllDifferent).
- Prasyarat: destinasi P harus dikunjungi sebelum Q (SOP). Prasyarat harus membentuk DAG.
- Waktu tempuh = ceil(jarak_euclid x road_factor / speed_kmh x 60) menit.
- Objektif "time": minimalkan waktu selesai kunjungan terakhir.
  Objektif "distance": minimalkan total jarak tempuh (tetap tunduk pada jam buka-tutup).

## Algoritma
CSP Backtracking + EDF (value ordering: jam tutup paling awal) + cek prasyarat +
Forward Checking (ceker domain wipeout) + Branch & Bound (batas bawah waktu / jarak).

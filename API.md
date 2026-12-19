# API Logic RouteEase (untuk tim Pygame)

```python
from logic import Destination, Problem, solve, load_scenarios, fmt, fmt_duration, to_min
```

## Input
Semua waktu = **menit sejak 00:00** (08:30 -> 510). Koordinat dalam km.

```python
d = Destination(name="Museum A", x=14, y=5, open=to_min("09:00"), close=to_min("16:00"), duration=120)
p = Problem(start_name="Hotel", start_x=3, start_y=16, depart=to_min("08:00"),
            destinations=[d, ...], speed_kmh=30.0)   # road_factor default 1.3
result = solve(p)            # solve(p, time_limit=15.0, max_trace=40000)
```
`load_scenarios(path)` -> list `Scenario(name, world=(w,h), problem)` dari JSON
(format: lihat `data/sample_scenarios.json`).

## Output: `SolveResult`
| field | arti |
|---|---|
| `feasible` | True bila ada rute valid |
| `order` | urutan indeks destinasi (0-based, sesuai `p.destinations`) |
| `stops` | list `Stop(index, name, arrive, start, finish, wait, travel, distance)` |
| `finish`, `total_time` | waktu selesai (menit) dan `finish - depart` |
| `total_distance` | km |
| `failures` | bila gagal: list `(nama_destinasi, alasan)` |
| `nodes`, `pruned_bb`, `pruned_fc`, `pruned_violation`, `elapsed` | statistik pencarian |
| `timed_out` | True bila batas waktu tercapai (hasil = terbaik sementara) |
| `trace` | jejak pencarian untuk animasi (di bawah) |

Format waktu untuk ditampilkan: `fmt(510) -> "08:30"`, `fmt_duration(135) -> "2 j 15 m"`.

## Trace (untuk visualisasi pencarian)
Tiap elemen `(kind, path, node, extra)`; `path` = tuple indeks destinasi yang sedang dikunjungi.

| kind | arti | node |
|---|---|---|
| `expand` | masuk ke destinasi `node` (extra = waktu selesai) | indeks |
| `violate` | `node` melanggar jam tutup, dilewati | indeks |
| `fc` | Forward Checking gagal; `node` = destinasi sisa yang jadi penyebab | indeks |
| `bb` | Branch & Bound memangkas cabang ini | None |
| `solution` | solusi lengkap lebih baik ditemukan | None |

## Aturan model
- Kunjungan harus **selesai** <= jam tutup. Tiba < buka -> menunggu sampai buka.
- Rute terbuka, tiap destinasi tepat sekali.
- Waktu tempuh = ceil(jarak_euclid x 1.3 / kecepatan x 60) menit.

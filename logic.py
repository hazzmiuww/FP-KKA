"""RouteEase - modul LOGIC (satu file, tanpa dependensi pygame).

Isi berurutan:
  1. MODEL     : utilitas waktu, Destination, Problem (matriks jarak/waktu)
  2. SOLVER    : CSP Backtracking + EDF + Forward Checking + Branch & Bound
  3. SKENARIO  : pemuat skenario dari file JSON

Pemakaian oleh tim UI/Pygame:
    from logic import Destination, Problem, solve, load_scenarios, fmt, to_min
"""
from __future__ import annotations

import json
import math
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import List, Optional, Tuple


# ============================================================================
# 1. MODEL
# ============================================================================
# Model data RouteEase: destinasi, masalah (problem), dan utilitas waktu.
#
# Semua waktu disimpan sebagai menit sejak 00:00 (mis. 08:30 -> 510).

# ----------------------------------------------------------------------------
# Utilitas waktu
# ----------------------------------------------------------------------------
def to_min(hhmm: str) -> int:
    """'08:30' -> 510"""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def fmt(minutes: float) -> str:
    """510 -> '08:30'"""
    t = int(round(minutes))
    return f"{(t // 60) % 24:02d}:{t % 60:02d}"


def fmt_duration(minutes: float) -> str:
    """135 -> '2 j 15 m'"""
    h, m = divmod(int(round(minutes)), 60)
    if h == 0:
        return f"{m} m"
    return f"{h} j {m:02d} m"


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------
@dataclass
class Destination:
    """Satu destinasi wisata = satu variabel CSP.

    open/close  : jendela waktu (domain) dalam menit
    duration    : lama kunjungan dalam menit
    x, y        : koordinat (km) pada peta
    """
    name: str
    x: float
    y: float
    open: int
    close: int
    duration: int


@dataclass
class Problem:
    start_name: str
    start_x: float
    start_y: float
    depart: int                      # t0, waktu berangkat
    destinations: List[Destination] = field(default_factory=list)
    speed_kmh: float = 30.0          # kecepatan rata-rata
    road_factor: float = 1.3         # jarak jalan = jarak garis lurus x faktor

    # -- geometri -----------------------------------------------------------
    def points(self) -> List[Tuple[float, float]]:
        """Indeks 0 = titik awal, 1..n = destinasi."""
        return [(self.start_x, self.start_y)] + [(d.x, d.y) for d in self.destinations]

    def distance_matrix(self) -> List[List[float]]:
        pts = self.points()
        return [[math.hypot(a[0] - b[0], a[1] - b[1]) * self.road_factor for b in pts] for a in pts]

    def time_matrix(self) -> List[List[int]]:
        """Waktu tempuh (menit, dibulatkan ke atas).

        Pembulatan ke atas tetap memenuhi pertidaksamaan segitiga, sehingga
        Forward Checking tetap valid (tidak memangkas solusi yang sah).
        """
        dm = self.distance_matrix()
        return [[math.ceil(round(d / self.speed_kmh * 60, 9)) for d in row] for row in dm]


# ============================================================================
# 2. SOLVER
# ============================================================================
# Solver RouteEase: CSP Backtracking + EDF + Forward Checking + Branch & Bound.
#
# Pemodelan CSP
# -------------
# Variabel   : urutan kunjungan dan waktu mulai tiap destinasi
# Domain     : jam operasional [open, close]
# Constraint : * kunjungan harus SELESAI sebelum/pada jam tutup
#              * waktu tiba = waktu selesai sebelumnya + waktu tempuh
#              * jika tiba sebelum buka, pengguna menunggu (mulai = open)
#              * tiap destinasi dikunjungi tepat satu kali (rute terbuka)
# Objektif   : minimalkan waktu selesai kunjungan terakhir.
#
# Alur satu state (sesuai flowchart algoritma di slide):
#     1. semua sudah dikunjungi?  -> update rute terbaik, backtrack
#     2. Branch & Bound           -> pangkas jika batas bawah >= solusi terbaik
#     3. urutkan kandidat (EDF)   -> jam tutup paling awal dahulu
#     4. hitung tiba/mulai/selesai, jika melanggar jam tutup -> catat & lewati
#     5. Forward Checking         -> sisa destinasi masih bisa dijadwalkan?
#     6. rekursi ke state berikutnya

INF = float("inf")


@dataclass
class Stop:
    index: int          # indeks destinasi (0-based) pada Problem.destinations
    name: str
    arrive: int
    start: int
    finish: int
    wait: int           # menit menunggu sampai buka
    travel: int         # menit tempuh dari titik sebelumnya
    distance: float     # km dari titik sebelumnya


@dataclass
class SolveResult:
    feasible: bool
    order: List[int] = field(default_factory=list)
    stops: List[Stop] = field(default_factory=list)
    finish: Optional[int] = None
    total_time: Optional[int] = None        # finish - depart
    total_distance: float = 0.0
    nodes: int = 0
    pruned_bb: int = 0
    pruned_violation: int = 0
    pruned_fc: int = 0
    elapsed: float = 0.0
    timed_out: bool = False
    failures: List[Tuple[str, str]] = field(default_factory=list)   # (destinasi, alasan)
    # trace pencarian untuk visualisasi: (kind, path, node, extra)
    #   kind: 'expand' | 'violate' | 'fc' | 'bb' | 'solution'
    trace: List[tuple] = field(default_factory=list)
    trace_truncated: bool = False


def build_stops(problem: Problem, order: List[int]) -> List[Stop]:
    """Hitung jadwal rinci (tiba, mulai, selesai) untuk urutan tertentu."""
    tm, dm = problem.time_matrix(), problem.distance_matrix()
    t, cur, stops = problem.depart, 0, []
    for j in order:
        d = problem.destinations[j]
        travel = tm[cur][j + 1]
        arrive = t + travel
        start = max(arrive, d.open)
        finish = start + d.duration
        stops.append(Stop(j, d.name, arrive, start, finish, start - arrive, travel, dm[cur][j + 1]))
        t, cur = finish, j + 1
    return stops


def solve(problem: Problem, time_limit: float = 15.0, max_trace: int = 40000) -> SolveResult:
    dests = problem.destinations
    n = len(dests)
    res = SolveResult(feasible=False)
    if n == 0:
        return res

    tm = problem.time_matrix()
    visited = [False] * n
    violations: Counter = Counter()        # destinasi penyebab pelanggaran
    best = {"finish": INF, "order": None}
    t_begin = time.perf_counter()

    def emit(kind, path, node=None, extra=None):
        if len(res.trace) < max_trace:
            res.trace.append((kind, tuple(path), node, extra))
        else:
            res.trace_truncated = True

    def dfs(cur: int, t: int, order: List[int]) -> None:
        if res.timed_out:
            return
        if (res.nodes & 255) == 0 and time.perf_counter() - t_begin > time_limit:
            res.timed_out = True
            return
        res.nodes += 1

        # 1. semua destinasi sudah dikunjungi -> update rute terbaik
        remaining = [j for j in range(n) if not visited[j]]
        if not remaining:
            if t < best["finish"]:
                best["finish"], best["order"] = t, list(order)
                emit("solution", order)
            return

        # 2. Branch & Bound: batas bawah waktu selesai
        lb = t + sum(dests[j].duration for j in remaining)
        for j in remaining:
            earliest = max(t + tm[cur][j + 1], dests[j].open) + dests[j].duration
            lb = max(lb, earliest)
        if lb >= best["finish"]:
            res.pruned_bb += 1
            emit("bb", order)
            return

        # 3. urutkan kandidat dengan EDF (jam tutup paling awal dulu)
        candidates = sorted(remaining, key=lambda j: (dests[j].close, dests[j].open, tm[cur][j + 1]))

        for j in candidates:
            d = dests[j]
            # 4. hitung waktu tiba / mulai / selesai, validasi jam tutup
            arrive = t + tm[cur][j + 1]
            start = max(arrive, d.open)
            finish = start + d.duration
            if finish > d.close:
                violations[j] += 1
                res.pruned_violation += 1
                emit("violate", order, j)
                continue

            # 5. Forward Checking: sisa destinasi masih layak dikunjungi dari j?
            culprit = None
            for k in remaining:
                if k == j:
                    continue
                dk = dests[k]
                if max(finish + tm[j + 1][k + 1], dk.open) + dk.duration > dk.close:
                    culprit = k
                    break
            if culprit is not None:
                violations[culprit] += 1
                res.pruned_fc += 1
                emit("fc", order + [j], culprit)
                continue

            # 6. rekursi, lalu backtrack
            visited[j] = True
            order.append(j)
            emit("expand", order, j, finish)
            dfs(j + 1, finish, order)
            order.pop()
            visited[j] = False

    dfs(0, problem.depart, [])
    res.elapsed = time.perf_counter() - t_begin

    if best["order"] is not None:
        res.feasible = True
        res.order = best["order"]
        res.stops = build_stops(problem, res.order)
        res.finish = res.stops[-1].finish
        res.total_time = res.finish - problem.depart
        res.total_distance = sum(s.distance for s in res.stops)
    else:
        res.failures = diagnose(problem, violations)
    return res


def diagnose(problem: Problem, violations: Counter) -> List[Tuple[str, str]]:
    """Cari destinasi penyebab kegagalan (rute tidak valid)."""
    tm = problem.time_matrix()
    out: List[Tuple[str, str]] = []
    for j, d in enumerate(problem.destinations):
        # skenario terbaik: langsung dari titik awal
        fin = max(problem.depart + tm[0][j + 1], d.open) + d.duration
        if fin > d.close:
            out.append((d.name, f"Paling cepat selesai {fmt(fin)}, padahal tutup {fmt(d.close)} "
                                f"(tidak bisa dikunjungi walau langsung dari titik awal)."))
        elif d.open + d.duration > d.close:
            out.append((d.name, "Durasi kunjungan lebih panjang dari jendela buka-tutup."))
    if out:
        return out
    # tidak ada yang mustahil sendirian -> konflik kombinasi antar destinasi
    for j, cnt in violations.most_common(3):
        d = problem.destinations[j]
        out.append((d.name, f"Sering melanggar jam tutup {fmt(d.close)} ({cnt}x) pada berbagai urutan; "
                            f"konflik dengan destinasi lain. Coba ubah jam/durasi atau hapus destinasi ini."))
    if not out:
        out.append(("-", "Tidak ada susunan rute yang memenuhi seluruh batasan waktu."))
    return out


# ============================================================================
# 3. SKENARIO
# ============================================================================
# Pemuat skenario dari assets/data/scenarios.json.

@dataclass
class Scenario:
    name: str
    world: tuple
    problem: Problem


def load_scenarios(path: str) -> List[Scenario]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    out = []
    for s in raw["scenarios"]:
        dests = [Destination(d["name"], d["x"], d["y"], to_min(d["open"]), to_min(d["close"]), d["duration"])
                 for d in s["destinations"]]
        prob = Problem(s["start"]["name"], s["start"]["x"], s["start"]["y"],
                       to_min(s["depart"]), dests, s.get("speed_kmh", 30.0))
        out.append(Scenario(s["name"], tuple(s.get("world", (28, 20))), prob))
    return out

"""RouteEase - modul LOGIC (satu file, tanpa dependensi pygame).

Isi berurutan:
  1. MODEL     : utilitas waktu, Destination, Problem (matriks jarak/waktu)
  2. SOLVER    : CSP Backtracking + EDF + Forward Checking + Branch & Bound
  3. VERIFIKASI: brute force (pembanding untuk laporan / mode perbandingan)
  4. SKENARIO  : pemuat skenario dari file JSON

Pemakaian oleh tim UI/Pygame:
    from logic import Destination, Problem, solve, load_scenarios, fmt, to_min
"""
from __future__ import annotations

import itertools
import json
import math
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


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
    """510 -> '08:30' (jam >= 24 tetap ditampilkan apa adanya, mis. '24:15')."""
    t = int(round(minutes))
    sign = "-" if t < 0 else ""
    t = abs(t)
    return f"{sign}{t // 60:02d}:{t % 60:02d}"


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
    prereq      : nama destinasi yang WAJIB dikunjungi sebelum destinasi ini
                  (batasan urutan kunjungan / precedence constraint)
    """
    name: str
    x: float
    y: float
    open: int
    close: int
    duration: int
    prereq: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        # biar aman kalau pemanggil mengirim list, bukan tuple
        if isinstance(self.prereq, (list, set)):
            self.prereq = tuple(self.prereq)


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

    # -- validasi struktur model --------------------------------------------
    def validate(self) -> List[str]:
        """Cek konsistensi model (bukan cek kelayakan rute).

        Mengembalikan daftar pesan kesalahan; kosong berarti model valid.
        Masalah 'tidak bisa dikunjungi karena jam' SENGAJA tidak masuk sini:
        itu diselesaikan solver dan dilaporkan lewat `failures`/`diagnose`.
        """
        errs: List[str] = []
        if self.speed_kmh <= 0:
            errs.append(f"Kecepatan harus > 0 (sekarang {self.speed_kmh}).")
        if self.road_factor <= 0:
            errs.append(f"Faktor jalan harus > 0 (sekarang {self.road_factor}).")
        if self.depart < 0:
            errs.append("Waktu berangkat tidak boleh negatif.")
        names = [d.name for d in self.destinations]
        seen = set()
        for nm in names:
            if not nm:
                errs.append("Ada destinasi tanpa nama.")
            elif nm in seen:
                errs.append(f"Nama destinasi ganda: '{nm}'.")
            seen.add(nm)
        name_set = set(names)
        for d in self.destinations:
            if d.duration <= 0:
                errs.append(f"'{d.name}': durasi harus > 0 (sekarang {d.duration}).")
            for p in d.prereq:
                if p == d.name:
                    errs.append(f"'{d.name}': tidak boleh menjadi prasyarat dirinya sendiri.")
                elif p not in name_set:
                    errs.append(f"'{d.name}': prasyarat '{p}' tidak ada di daftar destinasi.")
        # deteksi siklus prasyarat (A sebelum B sebelum A = mustahil)
        if not errs:
            errs.extend(_find_prereq_cycles(self.destinations))
        return errs


def _find_prereq_cycles(dests: List[Destination]) -> List[str]:
    graph = {d.name: [p for p in d.prereq if p != d.name] for d in dests}
    state: Dict[str, int] = {}          # 0/absen=belum, 1=sedang, 2=selesai
    out: List[str] = []

    def visit(node: str, stack: List[str]) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt, 0) == 1:
                cyc = stack[stack.index(nxt):] + [nxt]
                out.append("Prasyarat membentuk siklus: " + " -> ".join(cyc))
            elif state.get(nxt, 0) == 0:
                visit(nxt, stack)
        stack.pop()
        state[node] = 2

    for nm in graph:
        if state.get(nm, 0) == 0:
            visit(nm, [])
    return out


# ============================================================================
# 2. SOLVER
# ============================================================================
# Solver RouteEase: CSP Backtracking + EDF + Forward Checking + Branch & Bound.
#
# Pemodelan CSP
# -------------
# Variabel   : urutan kunjungan + waktu mulai tiap destinasi (rute terbuka)
# Domain     : destinasi yang belum dikunjungi dan masih layak waktu
# Constraint : * kunjungan harus SELESAI sebelum/pada jam tutup
#              * waktu tiba = waktu selesai sebelumnya + waktu tempuh
#              * jika tiba sebelum buka, pengguna menunggu (mulai = open)
#              * tiap destinasi dikunjungi tepat satu kali (AllDifferent)
#              * prasyarat: destinasi P harus sudah dikunjungi sebelum Q (SOP)
# Objektif   : "time"     -> minimalkan waktu selesai kunjungan terakhir
#              "distance" -> minimalkan total jarak tempuh
#
# Alur satu state (sesuai flowchart algoritma di slide):
#     1. semua sudah dikunjungi?  -> update rute terbaik, backtrack
#     2. Branch & Bound           -> pangkas jika batas bawah >= solusi terbaik
#     3. urutkan kandidat (EDF)   -> jam tutup paling awal dahulu
#     4. cek prasyarat            -> tolak bila ada prasyarat belum dikunjungi
#     5. hitung tiba/mulai/selesai, jika melanggar jam tutup -> catat & lewati
#     6. Forward Checking         -> sisa destinasi masih bisa dijadwalkan?
#     7. rekursi ke state berikutnya

INF = float("inf")
OBJECTIVES = ("time", "distance")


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
    objective: str = "time"
    order: List[int] = field(default_factory=list)
    stops: List[Stop] = field(default_factory=list)
    finish: Optional[int] = None
    total_time: Optional[int] = None        # finish - depart
    total_distance: float = 0.0
    nodes: int = 0
    pruned_bb: int = 0
    pruned_violation: int = 0
    pruned_fc: int = 0
    pruned_precedence: int = 0
    elapsed: float = 0.0
    timed_out: bool = False
    failures: List[Tuple[str, str]] = field(default_factory=list)   # (destinasi, alasan)
    # trace pencarian untuk visualisasi: (kind, path, node, extra)
    #   kind: 'expand' | 'violate' | 'precedence' | 'fc' | 'bb' | 'solution'
    #   path: tuple indeks destinasi yang SUDAH dikunjungi
    #   node: indeks destinasi yang jadi sorotan (lihat API.md)
    #   extra: data tambahan per kind (lihat API.md)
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


def solve(problem: Problem, time_limit: float = 15.0, max_trace: int = 40000,
          objective: str = "time") -> SolveResult:
    if objective not in OBJECTIVES:
        raise ValueError(f"objective harus salah satu dari {OBJECTIVES}, bukan {objective!r}")
    res = SolveResult(feasible=False, objective=objective)

    errors = problem.validate()
    if errors:
        res.failures = [("Model", e) for e in errors]
        return res

    dests = problem.destinations
    n = len(dests)
    if n == 0:
        # rute kosong sah: selesai tepat saat berangkat
        res.feasible = True
        res.finish = problem.depart
        res.total_time = 0
        res.total_distance = 0.0
        return res

    tm = problem.time_matrix()
    dm = problem.distance_matrix()
    name_to_idx = {d.name: i for i, d in enumerate(dests)}
    prereq_idx = [[name_to_idx[p] for p in d.prereq] for d in dests]
    durations = [d.duration for d in dests]
    opens = [d.open for d in dests]
    closes = [d.close for d in dests]

    visited = [False] * n
    violations: Counter = Counter()        # destinasi penyebab pelanggaran waktu
    best = {"value": INF, "order": None}
    t_begin = time.perf_counter()
    use_distance = objective == "distance"

    def emit(kind, path, node=None, extra=None):
        if len(res.trace) < max_trace:
            res.trace.append((kind, tuple(path), node, extra))
        else:
            res.trace_truncated = True

    def remaining_lb(cur: int, t: int, dist_so_far: float, remaining: List[int]) -> float:
        """Batas bawah nilai objektif untuk setiap penyelesaian dari state ini."""
        if use_distance:
            # Setiap destinasi sisa pasti punya satu sisi MASUK: dari cur (hanya
            # satu destinasi pertama) atau dari destinasi sisa lain. Jumlahkan
            # sisi masuk termurah per destinasi -> batas bawah yang sah.
            lb = dist_so_far
            m = len(remaining)
            for k in remaining:
                best_in = dm[cur][k + 1]
                if m > 1:
                    for o in remaining:
                        if o != k and dm[o + 1][k + 1] < best_in:
                            best_in = dm[o + 1][k + 1]
                lb += best_in
            return lb
        # objektif waktu: semua durasi sisa pasti dijalani, dan tiap destinasi
        # yang dipilih sekarang pun paling cepat selesai pada `earliest`.
        lb = t + sum(durations[j] for j in remaining)
        for j in remaining:
            earliest = max(t + tm[cur][j + 1], opens[j]) + durations[j]
            if earliest > lb:
                lb = earliest
        return lb

    def dfs(cur: int, t: int, dist_so_far: float, order: List[int]) -> None:
        if res.timed_out:
            return
        if (res.nodes & 63) == 0 and time.perf_counter() - t_begin > time_limit:
            res.timed_out = True
            return
        res.nodes += 1

        # 1. semua destinasi sudah dikunjungi -> update rute terbaik
        remaining = [j for j in range(n) if not visited[j]]
        if not remaining:
            value = dist_so_far if use_distance else t
            if value < best["value"]:
                best["value"], best["order"] = value, list(order)
                emit("solution", order, None, value)
            return

        # 2. Branch & Bound: pangkas jika batas bawah >= solusi terbaik
        if remaining_lb(cur, t, dist_so_far, remaining) >= best["value"]:
            res.pruned_bb += 1
            emit("bb", order)
            return

        # 3. urutkan kandidat dengan EDF (jam tutup paling awal dulu)
        candidates = sorted(remaining, key=lambda j: (closes[j], opens[j], tm[cur][j + 1]))

        for j in candidates:
            d = dests[j]

            # 4. constraint prasyarat (batasan urutan kunjungan)
            if any(not visited[p] for p in prereq_idx[j]):
                res.pruned_precedence += 1
                emit("precedence", order, j)
                continue

            # 5. hitung waktu tiba / mulai / selesai, validasi jam tutup
            travel = tm[cur][j + 1]
            arrive = t + travel
            start = max(arrive, d.open)
            finish = start + d.duration
            if finish > d.close:
                violations[j] += 1
                res.pruned_violation += 1
                emit("violate", order, j)
                continue

            # 6. Forward Checking: tiap sisa destinasi masih bisa dikunjungi
            #    paling lambat langsung setelah j? (waktu hanya maju, dan waktu
            #    tempuh memenuhi pertidaksamaan segitiga -> langsung = tercepat)
            culprit = None
            for k in remaining:
                if k == j:
                    continue
                if max(finish + tm[j + 1][k + 1], opens[k]) + durations[k] > closes[k]:
                    culprit = k
                    break
            if culprit is not None:
                violations[culprit] += 1
                res.pruned_fc += 1
                emit("fc", order, culprit, j)
                continue

            # 7. rekursi, lalu backtrack
            visited[j] = True
            order.append(j)
            emit("expand", order, j, finish)
            dfs(j + 1, finish, dist_so_far + dm[cur][j + 1], order)
            order.pop()
            visited[j] = False

    dfs(0, problem.depart, 0.0, [])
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
        if d.open > d.close:
            out.append((d.name, f"Jam buka {fmt(d.open)} lebih lambat dari jam tutup {fmt(d.close)}."))
            continue
        if d.open + d.duration > d.close:
            out.append((d.name, f"Durasi kunjungan {fmt_duration(d.duration)} lebih panjang dari "
                                f"jendela buka-tutup ({fmt(d.open)}-{fmt(d.close)})."))
            continue
        # skenario terbaik: langsung dari titik awal
        fin = max(problem.depart + tm[0][j + 1], d.open) + d.duration
        if fin > d.close:
            out.append((d.name, f"Paling cepat selesai {fmt(fin)}, padahal tutup {fmt(d.close)} "
                                f"(tidak bisa dikunjungi walau langsung dari titik awal)."))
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
# 3. VERIFIKASI
# ============================================================================
# Brute force (semua permutasi) untuk pembanding di laporan dan mode
# perbandingan di visualisasi. Hanya layak untuk n kecil (<= 9).

def brute_force_solve(problem: Problem, objective: str = "time") -> SolveResult:
    if objective not in OBJECTIVES:
        raise ValueError(f"objective harus salah satu dari {OBJECTIVES}, bukan {objective!r}")
    res = SolveResult(feasible=False, objective=objective)
    errors = problem.validate()
    if errors:
        res.failures = [("Model", e) for e in errors]
        return res
    dests = problem.destinations
    n = len(dests)
    if n == 0:
        res.feasible = True
        res.finish = problem.depart
        res.total_time = 0
        res.total_distance = 0.0
        return res
    if n > 9:
        raise ValueError("Brute force hanya untuk <= 9 destinasi.")
    name_to_idx = {d.name: i for i, d in enumerate(dests)}
    prereq_idx = [[name_to_idx[p] for p in d.prereq] for d in dests]
    tm = problem.time_matrix()
    dm = problem.distance_matrix()
    opens = [d.open for d in dests]
    closes = [d.close for d in dests]
    durs = [d.duration for d in dests]
    depart = problem.depart
    t_begin = time.perf_counter()
    best_val, best_order = INF, None
    for perm in itertools.permutations(range(n)):
        res.nodes += 1
        # cek prasyarat
        pos = [0] * n
        for i, j in enumerate(perm):
            pos[j] = i
        if any(pos[p] > pos[j] for j in range(n) for p in prereq_idx[j]):
            continue
        # simulasi jadwal
        t, cur, dist, ok = depart, 0, 0.0, True
        for j in perm:
            arrive = t + tm[cur][j + 1]
            finish = max(arrive, opens[j]) + durs[j]
            if finish > closes[j]:
                ok = False
                break
            dist += dm[cur][j + 1]
            t, cur = finish, j + 1
        if not ok:
            continue
        val = dist if objective == "distance" else t
        if val < best_val:
            best_val, best_order = val, list(perm)
    res.elapsed = time.perf_counter() - t_begin
    if best_order is not None:
        res.feasible = True
        res.order = best_order
        res.stops = build_stops(problem, best_order)
        res.finish = res.stops[-1].finish
        res.total_time = res.finish - problem.depart
        res.total_distance = sum(s.distance for s in res.stops)
    else:
        res.failures = [("-", "Tidak ada susunan rute yang memenuhi seluruh batasan (brute force).")]
    return res


def compare_objectives(problem: Problem, time_limit: float = 15.0) -> Tuple[SolveResult, SolveResult]:
    """Jalankan solver dengan objektif waktu selesai dan objektif jarak."""
    return (solve(problem, time_limit=time_limit, objective="time"),
            solve(problem, time_limit=time_limit, objective="distance"))


# ============================================================================
# 4. SKENARIO
# ============================================================================
# Pemuat skenario dari file JSON (lihat data/sample_scenarios.json).

@dataclass
class Scenario:
    name: str
    world: Tuple[float, float]          # ukuran peta (lebar, tinggi) dalam km
    problem: Problem
    description: str = ""


def load_scenarios(path: str) -> List[Scenario]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    out = []
    for s in raw["scenarios"]:
        dests = [Destination(d["name"], d["x"], d["y"], to_min(d["open"]), to_min(d["close"]),
                             d["duration"], tuple(d.get("prereq", ())))
                 for d in s["destinations"]]
        prob = Problem(s["start"]["name"], s["start"]["x"], s["start"]["y"],
                       to_min(s["depart"]), dests,
                       s.get("speed_kmh", 30.0), s.get("road_factor", 1.3))
        out.append(Scenario(s["name"], tuple(s.get("world", (28, 20))), prob, s.get("description", "")))
    return out


def scenario_to_dict(sc: Scenario) -> dict:
    """Kebalikan load_scenarios: satu Scenario -> dict siap-JSON."""
    p = sc.problem
    return {
        "name": sc.name,
        "description": sc.description,
        "world": list(sc.world),
        "start": {"name": p.start_name, "x": p.start_x, "y": p.start_y},
        "depart": fmt(p.depart),
        "speed_kmh": p.speed_kmh,
        "road_factor": p.road_factor,
        "destinations": [
            {"name": d.name, "x": d.x, "y": d.y, "open": fmt(d.open), "close": fmt(d.close),
             "duration": d.duration, "prereq": list(d.prereq)}
            for d in p.destinations
        ],
    }

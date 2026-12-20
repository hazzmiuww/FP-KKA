"""Uji solver RouteEase.

Jalankan dari folder mana pun:   python test_solver.py
Isi:
  1. 300 kasus acak (waktu) vs brute force
  2. 150 kasus acak (jarak) vs brute force
  3. 150 kasus acak dengan prasyarat (urutan wajib) vs brute force
  4. kasus tepi: model kosong, model tidak valid, diagnosa kegagalan, trace
  5. semua skenario di data/sample_scenarios.json vs brute force (n <= 8)
"""
import os
import random
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from logic import (Destination, Problem, brute_force_solve, build_stops, fmt,
                   load_scenarios, solve, to_min)

DATA = os.path.join(ROOT, "data", "sample_scenarios.json")


def random_problem(rng, n, with_prereq=False):
    ds = []
    for i in range(n):
        op = rng.randrange(8 * 60, 14 * 60, 30)
        dur = rng.choice([30, 45, 60, 90, 120])
        cl = op + dur + rng.randrange(0, 8 * 60, 30)
        prereq = ()
        if with_prereq and i > 0:
            # hanya destinasi berindeks lebih kecil -> dijamin tanpa siklus
            k = rng.randint(0, min(2, i))
            prereq = tuple(sorted(rng.sample([f"D{j}" for j in range(i)], k)))
        ds.append(Destination(f"D{i}", rng.uniform(0, 28), rng.uniform(0, 20), op, cl, dur, prereq))
    return Problem("S", rng.uniform(0, 28), rng.uniform(0, 20),
                   rng.randrange(7 * 60, 10 * 60, 15), ds)


def test_random():
    rng = random.Random(42)
    feas = infeas = 0
    for _ in range(300):
        p = random_problem(rng, rng.randint(1, 7))
        r, b = solve(p), brute_force_solve(p)
        if b.feasible:
            assert r.feasible and r.finish == b.finish, (r.finish, b.finish)
            assert [d.name for d in r.stops] == [p.destinations[i].name for i in r.order]
            feas += 1
        else:
            assert not r.feasible
            assert r.finish is None and r.stops == [] and r.failures
            infeas += 1
    print(f"[1] acak (waktu)      OK: {feas} feasible, {infeas} infeasible")


def test_random_distance():
    rng = random.Random(123)
    feas = infeas = 0
    for _ in range(150):
        p = random_problem(rng, rng.randint(1, 7))
        r, b = solve(p, objective="distance"), brute_force_solve(p, objective="distance")
        if b.feasible:
            assert r.feasible and abs(r.total_distance - b.total_distance) < 1e-9, \
                (r.total_distance, b.total_distance)
            feas += 1
        else:
            assert not r.feasible
            infeas += 1
    print(f"[2] acak (jarak)      OK: {feas} feasible, {infeas} infeasible")


def test_random_prereq():
    rng = random.Random(2024)
    feas = infeas = 0
    for _ in range(150):
        p = random_problem(rng, rng.randint(1, 7), with_prereq=True)
        for obj in ("time", "distance"):
            r, b = solve(p, objective=obj), brute_force_solve(p, objective=obj)
            if b.feasible:
                assert r.feasible, (obj, p)
                if obj == "time":
                    assert r.finish == b.finish, (r.finish, b.finish)
                else:
                    assert abs(r.total_distance - b.total_distance) < 1e-9
                # pastikan prasyarat benar-benar dipatuhi
                pos = {d.name: i for i, d in enumerate(r.stops)}
                for d in p.destinations:
                    for pr in d.prereq:
                        assert pos[pr] < pos[d.name]
            else:
                assert not r.feasible
        feas += 1 if r.feasible else 0
        infeas += 0 if r.feasible else 1
    print(f"[3] acak + prasyarat  OK: {feas} feasible, {infeas} infeasible")


def test_edges():
    # rute kosong sah
    p0 = Problem("S", 0, 0, 480, [])
    r0 = solve(p0)
    assert r0.feasible and r0.finish == 480 and r0.total_time == 0 and r0.order == []
    b0 = brute_force_solve(p0)
    assert b0.feasible and b0.finish == 480

    # durasi > jendela -> pesan diagnosa yang benar (bukan pesan 'paling cepat selesai')
    p = Problem("S", 0, 0, 480, [Destination("A", 1, 1, 600, 630, 60)])
    r = solve(p)
    assert not r.feasible
    nm, why = r.failures[0]
    assert nm == "A" and "Durasi kunjungan" in why, r.failures

    # open > close
    p = Problem("S", 0, 0, 480, [Destination("A", 1, 1, 700, 600, 30)])
    r = solve(p)
    assert not r.feasible and "lebih lambat dari jam tutup" in r.failures[0][1], r.failures

    # terlalu jauh dari titik awal
    p = Problem("S", 0, 0, 480, [Destination("A", 26, 19, 480, 560, 30)])
    r = solve(p)
    assert not r.feasible and "langsung dari titik awal" in r.failures[0][1], r.failures

    # model tidak valid: nama ganda, prasyarat tak dikenal, siklus, durasi <= 0
    p = Problem("S", 0, 0, 480, [
        Destination("A", 1, 1, 480, 900, 60, prereq=("B",)),
        Destination("B", 2, 2, 480, 900, 60, prereq=("A",)),
        Destination("A", 3, 3, 480, 900, 60),
    ])
    r = solve(p)
    assert not r.feasible and r.failures and all(nm == "Model" for nm, _ in r.failures)
    txt = " ".join(w for _, w in r.failures)
    assert "ganda" in txt
    p = Problem("S", 0, 0, 480, [Destination("A", 1, 1, 480, 900, -5)])
    assert not solve(p).feasible and "durasi" in solve(p).failures[0][1].lower()

    # prasyarat tak dikenal
    p = Problem("S", 0, 0, 480, [Destination("A", 1, 1, 480, 900, 60, prereq=("X",))])
    assert not solve(p).feasible and "tidak ada" in solve(p).failures[0][1]

    # prasyarat diri sendiri
    p = Problem("S", 0, 0, 480, [Destination("A", 1, 1, 480, 900, 60, prereq=("A",))])
    assert not solve(p).feasible and "sendiri" in solve(p).failures[0][1]

    # objective salah
    try:
        solve(Problem("S", 0, 0, 480, []), objective="x")
        raise AssertionError("harusnya ValueError")
    except ValueError:
        pass

    # fmt tidak membungkus jam ke modulo 24
    assert fmt(to_min("23:30")) == "23:30" and fmt(24 * 60 + 15) == "24:15"

    # trace: kind valid, path konsisten, solusi terakhir = hasil
    p = Problem("S", 0, 0, 480, [
        Destination("A", 2, 2, 480, 900, 30),
        Destination("B", 4, 4, 480, 900, 30),
        Destination("C", 6, 2, 480, 900, 30),
    ])
    r = solve(p)
    kinds = {e[0] for e in r.trace}
    assert kinds <= {"expand", "violate", "precedence", "fc", "bb", "solution"}
    for kind, path, node, extra in r.trace:
        if kind == "expand":
            assert path and path[-1] == node and isinstance(extra, int)
        elif kind == "fc":
            assert node is not None and node not in path
            assert extra is not None and extra not in path
        elif kind == "precedence":
            assert node is not None and node not in path
    sols = [e for e in r.trace if e[0] == "solution"]
    assert sols and sols[-1][1] == tuple(r.order)

    # trace terpotong: panjang dibatasi, flag trace_truncated menyala
    p = Problem("S", 0, 0, 480, [
        Destination("A", 2, 2, 480, 900, 30),
        Destination("B", 4, 4, 480, 900, 30),
        Destination("C", 6, 2, 480, 900, 30),
        Destination("D", 8, 4, 480, 900, 30),
    ])
    r = solve(p, max_trace=5)
    assert r.trace_truncated and len(r.trace) == 5 and r.feasible

    # timeout sangat kecil: timed_out menyala, tidak crash
    r = solve(p, time_limit=0.0)
    assert r.timed_out

    # scenario_to_dict <-> load_scenarios konsisten
    from logic import scenario_to_dict
    import json, tempfile
    sc = load_scenarios(DATA)[1]        # "Rute Wajib Urut" (punya prereq)
    raw = {"scenarios": [scenario_to_dict(sc)]}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(raw, f)
        tmp = f.name
    try:
        sc2 = load_scenarios(tmp)[0]
        assert sc2.name == sc.name and sc2.world == sc.world
        assert sc2.problem.time_matrix() == sc.problem.time_matrix()
        assert [d.prereq for d in sc2.problem.destinations] == [d.prereq for d in sc.problem.destinations]
        assert solve(sc2.problem).finish == solve(sc.problem).finish
    finally:
        os.unlink(tmp)
    print("[4] kasus tepi        OK")


def test_scenarios():
    scs = load_scenarios(DATA)
    assert scs, "sample_scenarios.json kosong"
    for sc in scs:
        for obj in ("time", "distance"):
            r = solve(sc.problem, objective=obj)
            print(f"    {sc.name:38s} {obj:8s} feasible={str(r.feasible):5s} nodes={r.nodes:<6d} "
                  f"bb={r.pruned_bb:<5d} fc={r.pruned_fc:<5d} pre={r.pruned_precedence:<4d} "
                  f"viol={r.pruned_violation:<5d} t={r.elapsed * 1000:.1f}ms")
            if len(sc.problem.destinations) <= 8:
                b = brute_force_solve(sc.problem, objective=obj)
                assert r.feasible == b.feasible, sc.name
                if r.feasible:
                    if obj == "time":
                        assert r.finish == b.finish, (sc.name, r.finish, b.finish)
                    else:
                        assert abs(r.total_distance - b.total_distance) < 1e-9
            if r.feasible:
                # jadwal hasil solve() konsisten dengan build_stops()
                assert build_stops(sc.problem, r.order) == r.stops
                assert all(s.finish <= sc.problem.destinations[s.index].close for s in r.stops)
            else:
                assert r.failures
    # skenario "Mustahil*" memang harus infeasible; sisanya feasible
    for sc in scs:
        r = solve(sc.problem)
        assert r.feasible == (not sc.name.startswith("Mustahil")), sc.name
    print(f"[5] skenario          OK: {len(scs)} skenario diverifikasi")


if __name__ == "__main__":
    test_random()
    test_random_distance()
    test_random_prereq()
    test_edges()
    test_scenarios()
    print("\nSEMUA TES LULUS")

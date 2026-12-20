"""Demo logic lewat terminal.

    python demo_cli.py            -> daftar skenario
    python demo_cli.py 0          -> jalankan skenario 0 (kedua objektif)
    python demo_cli.py 0 time     -> hanya objektif waktu selesai
    python demo_cli.py 0 distance -> hanya objektif jarak
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from logic import fmt, fmt_duration, load_scenarios, solve  # noqa: E402


def show(sc, objective):
    p = sc.problem
    r = solve(p, objective=objective)
    label = "WAKTU SELESAI" if objective == "time" else "JARAK TEMPUH"
    print(f"\n--- Objektif: {label} ---")
    if r.feasible:
        print(f"{'No':<3}{'Destinasi':<18}{'Tiba':<7}{'Mulai':<7}{'Selesai':<9}{'Tunggu':<8}{'Jarak(km)'}")
        for k, s in enumerate(r.stops, 1):
            print(f"{k:<3}{s.name:<18}{fmt(s.arrive):<7}{fmt(s.start):<7}{fmt(s.finish):<9}"
                  f"{s.wait:<8}{s.distance:.1f}")
        print(f"\nSelesai {fmt(r.finish)} | total waktu {fmt_duration(r.total_time)} | "
              f"total jarak {r.total_distance:.1f} km")
        if r.timed_out:
            print("PERINGATAN: batas waktu tercapai, hasil mungkin belum optimal.")
    else:
        print("TIDAK ADA RUTE VALID. Penyebab:")
        for name, why in r.failures:
            print(f" - {name}: {why}")
    print(f"Simpul={r.nodes}  dipangkas B&B={r.pruned_bb}  FC={r.pruned_fc}  "
          f"prasyarat={r.pruned_precedence}  pelanggaran={r.pruned_violation}  "
          f"waktu={r.elapsed * 1000:.1f} ms")


def main():
    scs = load_scenarios(os.path.join(ROOT, "data", "sample_scenarios.json"))
    if len(sys.argv) < 2:
        for i, s in enumerate(scs):
            print(f"[{i}] {s.name}  ({len(s.problem.destinations)} destinasi)")
            print(f"      {s.description}")
        print("\nContoh: python demo_cli.py 0 [time|distance]")
        return
    sc = scs[int(sys.argv[1])]
    p = sc.problem
    print(f"== {sc.name} ==\n{sc.description}\n")
    print(f"Berangkat dari {p.start_name} pukul {fmt(p.depart)}")
    n_pre = sum(len(d.prereq) for d in p.destinations)
    if n_pre:
        print("Batasan urutan:", "; ".join(f"{pr} sebelum {d.name}"
                                             for d in p.destinations for pr in d.prereq))
    obj = sys.argv[2] if len(sys.argv) > 2 else None
    for o in ([obj] if obj else ["time", "distance"]):
        show(sc, o)


if __name__ == "__main__":
    main()

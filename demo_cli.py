"""Demo logic lewat terminal.   python demo_cli.py [nomor_skenario]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from logic import load_scenarios, solve, fmt, fmt_duration

scs = load_scenarios(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sample_scenarios.json"))
if len(sys.argv) < 2:
    for i, s in enumerate(scs):
        print(f"[{i}] {s.name}")
    print("\nContoh: python demo_cli.py 0")
    sys.exit()

sc = scs[int(sys.argv[1])]
p = sc.problem
print(f"== {sc.name} ==\nBerangkat dari {p.start_name} pukul {fmt(p.depart)}\n")
r = solve(p)
if r.feasible:
    print(f"{'No':<3}{'Destinasi':<14}{'Tiba':<7}{'Mulai':<7}{'Selesai':<9}{'Tunggu':<8}{'Jarak(km)'}")
    for k, s in enumerate(r.stops, 1):
        print(f"{k:<3}{s.name:<14}{fmt(s.arrive):<7}{fmt(s.start):<7}{fmt(s.finish):<9}{s.wait:<8}{s.distance:.1f}")
    print(f"\nSelesai {fmt(r.finish)} | total waktu {fmt_duration(r.total_time)} | total jarak {r.total_distance:.1f} km")
else:
    print("TIDAK ADA RUTE VALID. Penyebab:")
    for name, why in r.failures:
        print(f" - {name}: {why}")
print(f"Simpul={r.nodes}  dipangkas B&B={r.pruned_bb}  FC={r.pruned_fc}  pelanggaran={r.pruned_violation}  "
      f"waktu={r.elapsed*1000:.1f} ms")

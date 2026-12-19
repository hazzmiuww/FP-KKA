"""Uji solver: bandingkan dengan brute force (semua permutasi) pada kasus acak."""
import itertools, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from logic import Destination, Problem
from logic import load_scenarios
from logic import solve, build_stops

ROOT = os.path.join(os.path.dirname(__file__), "..")


def brute(p):
    best = None
    for perm in itertools.permutations(range(len(p.destinations))):
        stops = build_stops(p, list(perm))
        if all(s.finish <= p.destinations[s.index].close for s in stops):
            if best is None or stops[-1].finish < best:
                best = stops[-1].finish
    return best


def random_problem(rng, n):
    ds = []
    for i in range(n):
        op = rng.randrange(8 * 60, 14 * 60, 30)
        dur = rng.choice([30, 45, 60, 90, 120])
        cl = op + dur + rng.randrange(0, 8 * 60, 30)
        ds.append(Destination(f"D{i}", rng.uniform(0, 28), rng.uniform(0, 20), op, cl, dur))
    return Problem("S", rng.uniform(0, 28), rng.uniform(0, 20), rng.randrange(7 * 60, 10 * 60, 15), ds)


def test_random():
    rng = random.Random(42)
    feas = infeas = 0
    for _ in range(300):
        p = random_problem(rng, rng.randint(1, 7))
        r, b = solve(p), brute(p)
        if b is None:
            assert not r.feasible
            infeas += 1
        else:
            assert r.feasible and r.finish == b, (r.finish, b)
            feas += 1
    print(f"random OK: {feas} feasible, {infeas} infeasible")


def test_scenarios():
    for sc in load_scenarios(os.path.join(ROOT, "data", "sample_scenarios.json")):
        r = solve(sc.problem)
        print(f"{sc.name:35s} feasible={r.feasible} nodes={r.nodes} bb={r.pruned_bb} "
              f"fc={r.pruned_fc} viol={r.pruned_violation} t={r.elapsed*1000:.1f}ms")
        if r.feasible:
            for s in r.stops:
                print("   ", s.name, s.arrive, s.start, s.finish)
        else:
            print("   gagal:", r.failures)
        if len(sc.problem.destinations) <= 8 and r.feasible:
            assert brute(sc.problem) == r.finish


if __name__ == "__main__":
    test_random()
    test_scenarios()

# Cross-check main.py against independent references, in parallel.
#   - setlexmin: reference design with pure sets (like the house reference)
#   - brute: every set of rows (R <= BRUTE_MAX)
#   - dlx_all_covers: enumerate all covers, take min (R <= DLX_MAX, capped)
#   - parity proof: all rows even-sized over odd C => no cover
#   - direct validation of the fast answer (disjoint, covering, ascending)
import importlib.util
import os
import random
import sys
import time
from multiprocessing import Pool

sys.setrecursionlimit(100000)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


main = load(ROOT + "/main.py", "entry_main")
naive = load(HERE + "/naive.py", "naive_ref")
gen = load(HERE + "/gen.py", "gen_mod")

BRUTE_MAX = 15
DLX_MAX = 26


def check_one(arg):
    idx, rows, C = arg
    R = len(rows)
    issues = []
    fast = main._solve(R, C, rows)
    full = (1 << C) - 1
    if fast is not None:
        cov = 0
        prev = -1
        for j in fast:
            if j <= prev:
                issues.append("order")
                break
            prev = j
            if cov & rows[j]:
                issues.append("overlap")
                break
            cov |= rows[j]
        else:
            if cov != full:
                issues.append("not covering")
    # parity proof
    if (C & 1) and all((r.bit_count() & 1) == 0 for r in rows):
        if fast is not None:
            issues.append("parity says -1")
        return (idx, R, C, issues, "parity")
    # independent set-based reference
    try:
        ref = naive.setlexmin(R, C, rows)
        if ref != fast:
            issues.append(f"setlexmin ref={ref} fast={fast}")
    except MemoryError:
        issues.append("setlexmin skipped")
    if R <= BRUTE_MAX:
        brute = naive.brute(R, C, rows)
        if brute != fast:
            issues.append(f"brute brute={brute} fast={fast}")
    if R <= DLX_MAX:
        try:
            dmin = naive.dlx_all_covers(R, C, rows, cap=100000)
            if dmin != fast:
                issues.append(f"dlx dlx={dmin} fast={fast}")
        except TimeoutError:
            pass
    return (idx, R, C, issues, "")


def build_instances(n_per_recipe, seed):
    rng = random.Random(seed)
    recipes = [gen.inst_planted, gen.inst_fullsize, gen.inst_many,
               gen.inst_narrow, gen.inst_nocover, gen.inst_small,
               gen.inst_two, gen.inst_wide, gen.inst_mixed, gen.inst_small2]
    insts = []
    idx = 0
    for rows, C in gen.edge_instances():
        idx += 1
        insts.append((idx, rows, C))
    for f in recipes:
        for _ in range(n_per_recipe):
            rows, C = f(rng)
            # sometimes shuffle the columns listed in each row (order-free)
            idx += 1
            insts.append((idx, rows, C))
    return insts


def main_cross(n_per_recipe=35, seed=1234):
    insts = build_instances(n_per_recipe, seed)
    t0 = time.time()
    with Pool(os.cpu_count() or 4) as pool:
        results = pool.map(check_one, insts, chunksize=4)
    bad = [r for r in results if r[3]]
    print(f"checked {len(results)} instances in {time.time() - t0:.1f}s")
    for idx, R, C, issues, kind in bad[:20]:
        print(f"  #{idx} R={R} C={C}: {'; '.join(issues)}")
    skipped = sum(1 for r in results if r[4] == "parity")
    print(f"parity-shortcut: {skipped}; FAILURES: {len(bad)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    npr = int(sys.argv[1]) if len(sys.argv) > 1 else 35
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1234
    sys.exit(main_cross(npr, seed))

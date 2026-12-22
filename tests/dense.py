# Adversarial lexicographic stress: many small dense instances, each verified
# by full brute force (R <= 15), plus set-based reference and cover enumeration.
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, ".")
import cross  # noqa: E402
import gen  # noqa: E402


def chk(a):
    return cross.check_one(a)[3]


def main(n=500, seed=777):
    rng = random.Random(seed)
    insts = [gen.inst_dense(rng) for _ in range(n)]
    args = [(i, rows, C) for i, (rows, C) in enumerate(insts)]
    t0 = time.time()
    with Pool(11) as p:
        res = p.map(chk, args, chunksize=8)
    bad = sum(1 for r in res if r)
    for i, r in enumerate(res):
        if r:
            print("FAIL", i, r)
    print(f"dense-small {n} instances (R 8-15, brute-verified): "
          f"{bad} failures in {time.time() - t0:.1f}s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 500,
                  int(sys.argv[2]) if len(sys.argv) > 2 else 777))

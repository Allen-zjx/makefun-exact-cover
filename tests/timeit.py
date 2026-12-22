# Time main.py over batches. Reports per-batch CPU (user+sys) via subprocess rusage,
# plus Python-startup floor. Usage: python3.13 tests/timeit.py [reps]
import os
import random
import subprocess
import sys
import resource
import tempfile

HERE = __file__.rsplit("/", 1)[0]
ROOT = HERE.rsplit("/", 1)[0]
sys.path.insert(0, HERE)
import gen  # noqa

KIT = ROOT + "/u-luna-dev-exact-exact-cover-benchmark-python-7f09e299-kit"
IN = tempfile.mkdtemp(prefix="mf_in_")
OUT = tempfile.mkdtemp(prefix="mf_out_")


def prep(name, src):
    for f in os.listdir(IN):
        os.remove(IN + "/" + f)
    path = IN + "/" + name + ".in"
    if src.startswith("/"):
        with open(src) as fh:
            data = fh.read()
    else:
        data = src
    open(path, "w").write(data)
    return path


def run_once():
    env = dict(os.environ, MAKEFUN_INPUT_DIR=IN, MAKEFUN_OUTPUT_DIR=OUT)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    subprocess.run(["python3.13", "-P", "-s", ROOT + "/main.py"],
                   env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return cpu


def timeit(name, src, reps):
    prep(name, src)
    times = sorted(run_once() for _ in range(reps))
    return times[len(times) // 2], times[0]


def gen_batch(n, recipes, seed):
    rng = random.Random(seed)
    insts = gen.gen_batch(rng, n, recipes)
    import io
    buf = io.StringIO()
    lines = [str(len(insts))]
    for rows, C in insts:
        lines.append(f"{len(rows)} {C}")
        for m in rows:
            cols = gen._bits(m)
            if rng.random() < 0.3:
                rng.shuffle(cols)
            lines.append(" ".join(str(c) for c in cols))
    buf.write("\n".join(lines) + "\n")
    return buf.getvalue()


def nocover_batch(n, seed):
    rng = random.Random(seed)
    insts = [gen.inst_nocover(rng) for _ in range(n)]
    lines = [str(len(insts))]
    for rows, C in insts:
        lines.append(f"{len(rows)} {C}")
        for m in rows:
            lines.append(" ".join(str(c) for c in gen._bits(m)))
    return "\n".join(lines) + "\n"


def fullsize_batch(n, seed):
    rng = random.Random(seed)
    insts = [gen.inst_fullsize(rng) for _ in range(n)]
    lines = [str(len(insts))]
    for rows, C in insts:
        lines.append(f"{len(rows)} {C}")
        for m in rows:
            lines.append(" ".join(str(c) for c in gen._bits(m)))
    return "\n".join(lines) + "\n"


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    print("startup floor:")
    c, m = timeit("startup", "1\n1 1\n0\n", reps)
    print(f"  1-row trivial: med={c*1e3:.2f}ms min={m*1e3:.2f}ms")
    print("public examples:")
    for eid in ["ex1-brief", "d1-edges", "p1-practice", "p2-hard"]:
        c, m = timeit(eid, KIT + "/examples/input/" + eid + ".in", reps)
        print(f"  {eid:12s}: med={c*1e3:.2f}ms min={m*1e3:.2f}ms")
    print("generated batches:")
    jobs = [
        ("nocover45", nocover_batch(45, 99)),
        ("full64x64", fullsize_batch(64, 7)),
        ("mixed64", gen_batch(64, [gen.inst_planted, gen.inst_fullsize,
                                   gen.inst_many, gen.inst_narrow, gen.inst_two,
                                   gen.inst_wide, gen.inst_small2], 11)),
    ]
    for name, data in jobs:
        c, m = timeit(name, data, reps)
        print(f"  {name:12s}: med={c*1e3:.2f}ms min={m*1e3:.2f}ms")


if __name__ == "__main__":
    main()

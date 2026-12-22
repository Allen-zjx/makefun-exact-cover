# End-to-end: write a batch file, run main.py as the graders do (env dirs,
# files only), and diff against the naive batch reference (tests/naive.py).
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gen  # noqa: E402

RECIPE_BATCHES = [
    ("mixed", [gen.inst_planted, gen.inst_fullsize, gen.inst_many,
               gen.inst_narrow, gen.inst_two, gen.inst_wide, gen.inst_small2]),
    ("nocover", [gen.inst_nocover]),
    ("small", [gen.inst_small]),
    ("planted", [gen.inst_planted]),
    ("wide", [gen.inst_wide]),
    ("many", [gen.inst_many]),
]


def write_batch(path, insts, rng):
    lines = [str(len(insts))]
    for rows, C in insts:
        lines.append(f"{len(rows)} {C}")
        for m in rows:
            cols = gen._bits(m)
            if rng.random() < 0.3:
                rng.shuffle(cols)
            lines.append(" ".join(str(c) for c in cols))
    open(path, "w").write("\n".join(lines) + "\n")


def main_e2e(seed=5):
    rng = random.Random(seed)
    tmp = tempfile.mkdtemp(prefix="mf_e2e_")
    indir = tmp + "/in"
    outdir = tmp + "/out"
    os.makedirs(indir)
    os.makedirs(outdir)
    fails = 0
    for name, recipes in RECIPE_BATCHES:
        insts = []
        while len(insts) < 64:
            f = rng.choice(recipes)
            insts.append(f(rng))
        p = indir + "/b.in"
        write_batch(p, insts, rng)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=indir, MAKEFUN_OUTPUT_DIR=outdir)
        subprocess.run(["python3.13", "-P", "-s", ROOT + "/main.py"],
                       env=env, check=True)
        ref = subprocess.run(["python3.13", HERE + "/naive.py", p],
                             capture_output=True, text=True, check=True)
        got = open(outdir + "/b.out").read()
        exp = ref.stdout
        if got.rstrip("\n") != exp.rstrip("\n"):
            gl = got.split("\n")
            el = exp.split("\n")
            fails += 1
            print(f"{name}: MISMATCH")
            for i, (a, b) in enumerate(zip(gl, el)):
                if a != b:
                    print(f"  line {i}: got={a[:80]!r} exp={b[:80]!r}")
        else:
            print(f"{name}: OK ({len(insts)} instances)")
        os.remove(p)
        os.remove(outdir + "/b.out")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main_e2e(int(sys.argv[1]) if len(sys.argv) > 1 else 5))

# Instance generator following the brief's batch recipes (see RULES, "The hidden tests").
import random


def _bits(m):
    out = []
    while m:
        b = m & -m
        out.append(b.bit_length() - 1)
        m ^= b
    return out


def row_mask(cols, rng, shuffle):
    r = 0
    for c in cols:
        r |= 1 << c
    return r


def partition(rng, C, minsz, maxsz, singles_p=0.0):
    """Partition columns 0..C-1 into groups of sizes in [minsz, maxsz]
    (with probability singles_p a single leftover column forms its own part)."""
    cols = list(range(C))
    rng.shuffle(cols)
    parts = []
    i = 0
    while i < C:
        rem = C - i
        if rem == 1:
            parts.append([cols[i]])
            i += 1
            continue
        if minsz == 1 and rng.random() < singles_p and rem >= 1:
            parts.append([cols[i]])
            i += 1
            continue
        hi = min(maxsz, rem)
        lo = min(minsz, rem)
        if lo == hi:
            g = [cols[i:i + lo]]
        else:
            g = [cols[i:i + rng.randint(lo, hi)]]
        i += len(g[0])
        parts.append(g[0])
    rng.shuffle(parts)
    return parts


def rand_row(rng, C, lo, hi, existing):
    while True:
        k = rng.randint(lo, min(hi, C))
        cols = rng.sample(range(C), k)
        m = row_mask(cols, rng, False)
        yield_me = m
        if m not in existing:
            return m, cols


def inst_planted(rng, R=64, C=None, pmin=2, pmax=3, singles_p=0.5,
                 dlo=2, dhi=3, planted_last=True, shuffle=True):
    C = C or rng.randint(26, 30)
    parts = partition(rng, C, pmin, pmax, singles_p)
    planted = [row_mask(p, rng, shuffle) for p in parts]
    existing = set(planted)
    decoys = []
    while len(decoys) + len(planted) < R:
        k = rng.randint(dlo, dhi)
        if k > C:
            k = C
        cols = rng.sample(range(C), k)
        m = row_mask(cols, rng, shuffle)
        decoys.append(m)
        existing.add(m)
    rng.shuffle(decoys)
    rows = (decoys + planted) if planted_last else (planted + decoys)
    rows = rows[:R]
    rng.shuffle(rows[-min(len(rows), 8):]) if False else None
    return rows, C


def inst_fullsize(rng, R=64, C=30):
    parts = partition(rng, C, 2, 3, 0.3)
    planted = [row_mask(p, rng, True) for p in parts]
    rows = list(planted)
    while len(rows) < R:
        k = rng.randint(1, 4)
        cols = rng.sample(range(C), k)
        rows.append(row_mask(cols, rng, True))
    head = rows[:len(planted)]
    tail = rows[len(planted):]
    rng.shuffle(head)
    rng.shuffle(tail)
    return head + tail, C


def inst_many(rng, C=None, nsplit=None, ndec=None):
    C = C or rng.randint(24, 30)
    nsplit = nsplit or rng.randint(3, 6)
    rows = []
    for _ in range(nsplit):
        parts = partition(rng, C, 1, 3, 0.15)
        rows.extend(row_mask(p, rng, True) for p in parts)
    # dedupe rows exactly (recipe says "three to six different splits")
    seen = set()
    ded = []
    for r in rows:
        if r not in seen:
            seen.add(r)
            ded.append(r)
    rows = ded
    ndec = ndec if ndec is not None else rng.randint(0, 12)
    for _ in range(ndec):
        k = rng.randint(2, 6)
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    rng.shuffle(rows)
    return rows, C


def inst_narrow(rng, R=64):
    C = rng.randint(24, 30)
    parts = partition(rng, C, 1, 3, 0.4)
    planted = [row_mask(p, rng, True) for p in parts]
    rows = []
    while len(rows) + len(planted) < R:
        k = rng.randint(1, 3)
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    rng.shuffle(rows)
    return rows + planted, C


def inst_nocover(rng):
    C = rng.choice([25, 27, 29])
    rows = []
    cov = 0
    while len(rows) < 64:
        a, b = rng.sample(range(C), 2)
        rows.append((1 << a) | (1 << b))
        cov |= (1 << a) | (1 << b)
    if cov != (1 << C) - 1:
        # force coverage: for each missing column add a row by replacing a pair
        for c in range(C):
            if not (cov >> c) & 1:
                other = rng.randrange(C)
                rows[rng.randrange(64)] = (1 << c) | (1 << other)
                cov |= (1 << c)
    return rows, C


def inst_small(rng):
    R = rng.randint(1, 12)
    C = rng.randint(1, 10)
    rows = []
    for _ in range(R):
        k = rng.randint(1, max(1, min(4, C)))
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    return rows, C


def inst_two(rng):
    C = rng.randint(24, 30)
    # cover A: few wide rows
    partsA = partition(rng, C, 1, 10)
    wide = [row_mask(p, rng, True) for p in partsA]
    # ensure widths mostly 5-10: re-partition until max width <= 10 and few parts
    tries = 0
    while (len(wide) < 3 or max(_bits(m) and m.bit_count() for m in wide) < 4) and tries < 20:
        partsA = partition(rng, C, 5, 10)
        wide = [row_mask(p, rng, True) for p in partsA]
        tries += 1
    partsB = partition(rng, C, 1, 3, 0.3)
    narrow = [row_mask(p, rng, True) for p in partsB]
    rows = wide + narrow
    for _ in range(rng.randint(2, 10)):
        k = rng.randint(2, 5)
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    rng.shuffle(rows)
    return rows, C


def inst_wide(rng):
    C = rng.randint(26, 30)
    parts = partition(rng, C, 1, 12)
    planted = [row_mask(p, rng, True) for p in parts]
    R = rng.randint(40, 64)
    rows = []
    while len(rows) + len(planted) < R:
        k = rng.randint(8, 15)
        if k > C:
            k = C
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    rng.shuffle(rows)
    return rows + planted, C


def inst_mixed(rng):
    f = rng.choice([inst_planted, inst_fullsize, inst_many, inst_narrow,
                    inst_two, inst_wide, inst_small2])
    return f(rng)


def inst_small2(rng):
    R = rng.randint(20, 40)
    C = rng.randint(12, 24)
    rows = []
    for _ in range(R):
        k = rng.randint(1, 5)
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    return rows, C


def edge_instances():
    out = []
    out.append(([1], 1))                     # one row over one column
    out.append(([1, 1, 1], 1))               # three equal rows
    out.append(([1, 2], 4))                  # a column in no row -> -1
    full30 = (1 << 30) - 1
    out.append(([full30] + [1 << i for i in range(30)], 30))
    out.append(([1 << i for i in range(30)] + [full30], 30))
    out.append(([(1 << (i % 12)) for i in range(64)], 12))  # 64 one-col rows over 12
    # cover that needs every row: rows = singletons, all needed
    out.append(([1 << i for i in range(10)], 10))
    # 64 one-column rows over 30 columns
    out.append(([1 << (i % 30) for i in range(64)], 30))
    # 30 one-col rows + a [28,29] row + random pairs (rows 0..28 singles)
    rows = [1 << i for i in range(29)] + [(1 << 28) | (1 << 29)]
    rng = random.Random(7)
    for _ in range(33):
        a, b = rng.sample(range(30), 2)
        rows.append((1 << a) | (1 << b))
    out.append((rows, 30))
    # out-of-order row: same set written differently, plus dup masks
    out.append(([0b101, 0b010, 0b101], 3))
    out.append(([0b110, 0b001, 0b110, 0b111], 3))
    # impossible though every column appears and span ok
    out.append(([0b011, 0b110, 0b101], 4))
    return out


def gen_batch(rng, n, recipes):
    """Return list of (rows, C) tuples."""
    insts = []
    for _ in range(n):
        f = rng.choice(recipes)
        rows, C = f(rng)
        insts.append((rows, C))
    return insts


def write_batch(path, insts, shuffle_rows_in_row_p=0.0, rng=None):
    lines = [str(len(insts))]
    for rows, C in insts:
        lines.append(f"{len(rows)} {C}")
        for m in rows:
            cols = _bits(m)
            if rng and rng.random() < shuffle_rows_in_row_p:
                rng.shuffle(cols)
            lines.append(" ".join(str(c) for c in cols))
    open(path, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    import sys
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    out = sys.argv[3] if len(sys.argv) > 3 else "/tmp/gen.in"
    rng = random.Random(seed)
    recipes = [inst_planted, inst_fullsize, inst_many, inst_narrow,
               inst_nocover, inst_small, inst_two, inst_wide, inst_mixed]
    insts = gen_batch(rng, n, recipes)
    write_batch(out, insts, 0.3, rng)
    print(f"wrote {len(insts)} instances to {out}")


def inst_dense(rng):
    """Adversarial lexicographic tests: small enough for full brute force."""
    R = rng.randint(8, 15)
    C = rng.randint(5, 12)
    rows = []
    for _ in range(R):
        k = rng.randint(1, min(5, C))
        rows.append(row_mask(rng.sample(range(C), k), rng, True))
    return rows, C

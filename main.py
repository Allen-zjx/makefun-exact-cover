# Exact Exact Cover Benchmark (Python)
#
# For each instance in a batch, write the lexicographically smallest exact
# cover (row indices ascending, lists compared number by number), or -1.
#
# Method. Rows are bitmasks over columns (C <= 30, so one machine int each).
# The answer is built row by row: the next row is the smallest index that
# fits (disjoint from the columns already covered) and leaves the remaining
# columns exactly coverable by strictly later rows. That feasibility
# question is answered by a column-first search (Algorithm X style: branch
# on the column with the fewest remaining candidate rows) over bitmasks,
# memoized per query, with two prefilter tests per query: (1) every column
# of the remaining set is touched by some later row (the search's first
# node catches this anyway), and (2) a GF(2) linear-span test: a set U
# exactly covered by later rows is the XOR sum of some of them, so U must
# lie inside the GF(2) span of the later rows. Suffix bases (per row-index
# threshold) are built lazily. The span test settles the no-cover batches
# almost for free.
import os

_BIT_LENGTH = int.bit_length
_BIT_COUNT = int.bit_count


def _search(U, cl, rows, memo):
    # Can U be exactly covered by the allowed rows (cl[c] = bitmask of
    # allowed rows touching column c)?  Failures are memoized on U.
    if not U:
        return True
    v = memo.get(U)
    if v is not None:
        return v
    u = U
    best = 0
    bestn = 65
    while u:
        b = u & -u
        u ^= b
        cand = cl[_BIT_LENGTH(b) - 1]
        n = _BIT_COUNT(cand)
        if n < bestn:
            bestn = n
            best = cand
            if not n:
                break
    if not bestn:
        memo[U] = False
        return False
    if bestn == 1:
        r = rows[_BIT_LENGTH(best) - 1]
        if r & ~U:
            memo[U] = False
            return False
        return _search(U ^ r, cl, rows, memo)
    c = best
    while c:
        b = c & -c
        c ^= b
        r = rows[_BIT_LENGTH(b) - 1]
        if r & ~U:
            continue
        if _search(U ^ r, cl, rows, memo):
            return True
    memo[U] = False
    return False


def _solve(R, C, rows):
    full = (1 << C) - 1
    union = 0
    cw = [0] * C
    i = 0
    for r in rows:
        union |= r
        x = r
        while x:
            b = x & -x
            x ^= b
            cw[_BIT_LENGTH(b) - 1] |= 1 << i
        i += 1
    if union != full:
        return None
    # The whole set of columns must lie in the GF(2) span of the rows.
    basis = [0] * C
    for r in rows:
        x = r
        while x:
            k = _BIT_LENGTH(x) - 1
            b = basis[k]
            if b:
                x ^= b
            else:
                basis[k] = x
                break
    x = full
    while x:
        k = _BIT_LENGTH(x) - 1
        b = basis[k]
        if not b:
            return None
        x ^= b
    # Suffix bases: bas[t] = GF(2) basis of rows[t:], built lazily.
    bas = [None] * (R + 1)
    bas[R] = [0] * C
    allR = (1 << R) - 1
    covered = 0
    s = 0
    out = []
    while covered != full:
        for j in range(s, R):
            r = rows[j]
            if r & covered:
                continue
            U = full ^ covered ^ r
            if not U:
                out.append(j)
                covered |= r
                s = j + 1
                break
            t = j + 1
            t0 = t
            while bas[t0] is None:
                t0 += 1
            cur = bas[t0]
            while t0 > t:
                t0 -= 1
                cur = cur.copy()
                x = rows[t0]
                while x:
                    k = _BIT_LENGTH(x) - 1
                    b = cur[k]
                    if b:
                        x ^= b
                    else:
                        cur[k] = x
                        break
                bas[t0] = cur
            x = U
            while x:
                k = _BIT_LENGTH(x) - 1
                b = cur[k]
                if b:
                    x ^= b
                else:
                    break
            else:
                L = allR ^ ((1 << t) - 1)
                cl = [w & L for w in cw]
                if _search(U, cl, rows, {}):
                    out.append(j)
                    covered |= r
                    s = j + 1
                    break
        else:
            return None
    return out


def run_batch(data):
    lines = data.split("\n")
    p = 0
    T = int(lines[p])
    p += 1
    res = []
    for _ in range(T):
        line = lines[p]
        p += 1
        sp = line.index(" ")
        R = int(line[:sp])
        C = int(line[sp + 1:])
        rows = []
        for _ in range(R):
            line = lines[p]
            p += 1
            m = 0
            for tk in line.split(" "):
                m |= 1 << int(tk)
            rows.append(m)
        sol = _solve(R, C, rows)
        if sol is None:
            res.append("-1")
        else:
            res.append(" ".join(map(str, sol)))
    return "\n".join(res) + "\n"


def main():
    idir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    odir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = os.listdir(idir)[0]
    f = open(idir + "/" + name, "rb")
    data = f.read()
    f.close()
    out = run_batch(data.decode())
    try:
        os.mkdir(odir)
    except FileExistsError:
        pass
    f = open(odir + "/" + name[:-2] + "out", "w", encoding="utf-8")
    f.write(out)
    f.close()


if __name__ == "__main__":
    main()

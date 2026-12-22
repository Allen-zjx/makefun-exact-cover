# Naive / reference solvers used only for cross-checking main.py.
import sys


def brute(R, C, rows):
    """Try every set of rows. Returns lexicographically smallest cover list or None."""
    full = (1 << C) - 1
    best = None
    for mask in range(1 << R):
        cov = 0
        chosen = []
        ok = True
        m = mask
        i = 0
        while m:
            if m & 1:
                r = rows[i]
                if cov & r:
                    ok = False
                    break
                cov |= r
                chosen.append(i)
            m >>= 1
            i += 1
        if not ok or cov != full:
            continue
        if best is None or chosen < best:
            best = chosen
    return best


def lexmin_rows(i, covered, R, full, rows, memo):
    """Row-order search: smallest next index that fits and still completes."""
    if covered == full:
        return ()
    key = (i, covered)
    v = memo.get(key)
    if v is not None:
        return v
    res = None
    for j in range(i, R):
        r = rows[j]
        if r & covered:
            continue
        rest = lexmin_rows(j + 1, covered | r, R, full, rows, memo)
        if rest is not None:
            res = (j,) + rest
            break
    memo[key] = res
    return res


def ref_lexmin(R, C, rows):
    full = (1 << C) - 1
    out = lexmin_rows(0, 0, R, full, rows, {})
    return None if out is None else list(out)


def dlx_all_covers(R, C, rows, cap=2_000_000):
    """Independent check: enumerate every exact cover (DLX over dicts of sets),
    return the lexicographically smallest, or None. Exponential output: only
    for instances with few covers. Raises TimeoutError past `cap` solutions."""
    cols = {}
    for i, r in enumerate(rows):
        c = r
        while c:
            b = c & -c
            cols[b.bit_length() - 1] = None
            c ^= b
    cand = {c: [] for c in cols}
    for i, r in enumerate(rows):
        c = r
        while c:
            b = c & -c
            cand[b.bit_length() - 1].append(i)
            c ^= b
    if len(cand) != C:
        return None
    covers = []
    count = [0]

    def solve(remaining, chosen):
        count[0] += 1
        if count[0] > cap:
            raise TimeoutError("cover enumeration blew past cap")
        if not remaining:
            covers.append(sorted(chosen))
            return
        # pick smallest-id column for determinism (any order enumerates all)
        c = min(remaining)
        rows_c = [i for i in cand[c] if i not in chosen]
        for i in rows_c:
            r = rows[i]
            if any(x not in remaining for x in bits(r)):
                continue
            nr = set(remaining)
            for x in bits(r):
                nr.discard(x)
            chosen.append(i)
            solve(nr, chosen)
            chosen.pop()

    def bits(m):
        out = []
        while m:
            b = m & -m
            out.append(b.bit_length() - 1)
            m ^= b
        return out

    solve(set(range(C)), [])
    if not covers:
        return None
    return min(covers)


def setlexmin(R, C, rows):
    """Reference design (like the house reference): build the answer row by
    row; a row is taken when the columns left stay exactly coverable by
    strictly later rows, tested by a set-based Algorithm X existence search.
    Pure sets throughout: independent of the bitmask implementation."""
    rowsets = []
    allc = frozenset(range(C))
    for r in rows:
        s = set()
        c = r
        while c:
            b = c & -c
            s.add(b.bit_length() - 1)
            c ^= b
        rowsets.append(frozenset(s))
    union = frozenset().union(*rowsets) if rowsets else frozenset()
    if union != allc:
        return None
    memo = {}

    def exists(U, t):
        if not U:
            return True
        key = (U, t)
        v = memo.get(key)
        if v is not None:
            return v
        if len(memo) > 4_000_000:
            raise MemoryError("setlexmin memo blew up")
        best = None
        for c in U:
            candr = [i for i in range(t, R)
                     if c in rowsets[i] and rowsets[i] <= U]
            if not candr:
                memo[key] = False
                return False
            if best is None or len(candr) < len(best):
                best = candr
        for i in best:
            if exists(U - rowsets[i], t):
                memo[key] = True
                return True
        memo[key] = False
        return False

    covered = frozenset()
    s = 0
    out = []
    while covered != allc:
        for j in range(s, R):
            rs = rowsets[j]
            if rs & covered:
                continue
            if exists(allc - covered - rs, j + 1):
                out.append(j)
                covered |= rs
                s = j + 1
                break
        else:
            return None
    return out

if __name__ == "__main__":
    # batch file mode: read .in, write answers to stdout using ref_lexmin
    sys.setrecursionlimit(10000)
    data = open(sys.argv[1]).read()
    lines = data.split("\n")
    p = 0
    T = int(lines[p]); p += 1
    out = []
    for _ in range(T):
        line = lines[p]; p += 1
        R, C = map(int, line.split())
        rows = []
        for _ in range(R):
            line = lines[p]; p += 1
            m = 0
            for tk in line.split():
                m |= 1 << int(tk)
            rows.append(m)
        sol = setlexmin(R, C, rows)
        out.append("-1" if sol is None else " ".join(map(str, sol)))
    print("\n".join(out))

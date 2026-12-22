# Exact Exact Cover Benchmark (Python)

Entry for the make.fun **Exact Exact Cover Benchmark (Python)** code bounty
(fastest wins). Each run reads one batch of up to 64 exact-cover instances
(`R <= 64` rows, `C <= 30` columns) from `/input/<id>.in` and writes the
lexicographically smallest exact cover of each instance — its row indices in
ascending order, single-space separated, compared number by number — or `-1`,
one line per instance, to `/output/<id>.out`.

## How it works

`main.py` (standard library only, Python 3.13):

1. **Bitmasks.** Every row becomes one int over its columns (`C <= 30`), and
   every column keeps the bitmask of rows touching it, so the whole instance
   fits in a handful of machine words and set operations are C-level `int`
   operations.
2. **Lex-minimal by construction.** The cover is built row by row: the next
   row is the *smallest index* that (a) fits (disjoint from the columns
   already covered) and (b) leaves the remaining columns exactly coverable by
   strictly later rows. Feasible first-index, then recurse — greedy is exact
   for lexicographic order over ascending lists.
3. **Feasibility = column-first search (Algorithm X on bitmasks), memoized
   per query.** Branch on the column of the remaining set with the fewest
   remaining candidate rows; a column with no candidate fails; a column with
   one candidate is taken without branching. Failures are memoized on the
   remaining-column mask.
4. **GF(2) span prefilter.** A set of columns exactly covered by later rows
   is the XOR sum of some of those rows, so it must lie inside their GF(2)
   span. Suffix bases (basis of rows at index `t` and later, for every `t`
   queried, built lazily) give an O(rows-in-xor) rejection test before any
   search. This settles every instance whose rows are all even-sized over an
   odd column count (the no-cover batches, where the answer is always `-1`)
   in microseconds, and kills most failing greedy candidates without
   search.
5. **Fast rejection prelude.** A column contained in no row (`union != full`)
   and a full vector outside the span of all rows answer `-1` immediately.

## Local testing

```sh
# public examples: outputs must match examples/reference byte-for-byte
KIT=u-luna-dev-exact-exact-cover-benchmark-python-7f09e299-kit
mkdir -p /tmp/mf_in /tmp/mf_out
cp $KIT/examples/input/p1-practice.in /tmp/mf_in/
MAKEFUN_INPUT_DIR=/tmp/mf_in MAKEFUN_OUTPUT_DIR=/tmp/mf_out python3.13 -P -s main.py
diff /tmp/mf_out/p1-practice.out $KIT/examples/reference/p1-practice.out

# cross-check vs independent references: set-based reference design,
# full brute force (R <= 15), exhaustive cover enumeration, parity proofs
python3.13 tests/cross.py 300 555      # ~3,000 random recipe instances
python3.13 tests/dense.py 2000 999     # 2,000 dense small brute-verified
python3.13 tests/e2e.py                 # 6 batches of 64 through the real files

# timings (whole-process CPU incl. ~17 ms interpreter startup)
python3.13 tests/timeit.py 9
```

On this machine (slowest of 9 reps median, whole run): trivial batch 17 ms
(= startup floor), p2-hard 45 no-cover instances 18 ms, d1-edges 40 ms,
p1-practice 64 mixed instances 54 ms. The house reference takes ~190-210 ms
per run on a test machine like make.fun's graders; this runs at a small
fraction of that.

## Layout

- `main.py` — the entry (repo root, as the brief requires)
- `tests/` — generator and checkers (`gen.py`, `naive.py`, `cross.py`,
  `dense.py`, `e2e.py`, `timeit.py`), not used at grading
- `.makefun/owner.json` — claim file

MIT licensed.

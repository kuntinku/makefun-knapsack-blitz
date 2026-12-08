# makefun-knapsack-blitz

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kuntinku/makefun-knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kuntinku/makefun-knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver for make.fun's `0/1 Knapsack Blitz: Fastest Solver Wins`
— one Python 3.13 program, stdlib only, no network. It reads the batch from
`/input/<id>.in` and writes one optimal value per case to `/output/<id>.out`
(standard input is closed and standard output is not read, so the file paths
are the whole interface).

## How it solves

Every case meets at least one of four bounds, so the solver dispatches per
case to the cheapest exact method:

- **Take-all fast path** — if every usable item fits, the answer is their
  total value (covers the 15,000-item cases in ~13 ms).
- **Capacity DP** — when `n × W ≤ 2,000,000`. Plain descending loops (no
  per-item list allocations: on CPython that beats `map`/comprehension
  variants). Items sharing a weight are grouped: taking `j` of a group
  adds the sum of its `j` best values, a concave prefix sum, so the group
  transition is a max-plus convolution with monotone argmax, done by
  divide and conquer in `O(W log W)` instead of `O(k·W)`.
- **Value DP** — when `n × total-value ≤ 2,000,000`: `dp[x]` is the minimum
  weight achieving value `x`, with the same grouping trick on equal values
  (smallest-weights prefix sums are convex).
- **Meet in the middle** — when `n ≤ 30`: both halves subset-enumerated,
  the right half pruned to its Pareto frontier, binary search per left
  subset.
- A Pareto-frontier DP is kept as a fallback for any case none of the
  above covers (the rules say there is none).

One deliberate non-optimization: there is **no dominance pruning**. In 0/1
knapsack a dominated item can still belong to the optimum together with its
dominator (e.g. `(4,40)` dominates `(6,30)` at `W=10`, yet the optimum
takes both for 70), so dropping dominated items is not exact — an early
version did that and failed the first public example.

## Grade-local (kit's own grader, `--driver process`, Python 3.13.18)

- **Score 100, 4/4 public examples, 100/100 points** — ex1-brief, ex2-brief
  (0 and 11, not 0 and 6), ex3-edges, p1-practice all pass; L1 regrade
  reproduced byte for byte.
- Per-case wall time, fresh process including interpreter start: ex1–ex3
  ~30 ms, p1-practice ~113 ms, against 1.0–1.6 s caps.
- Local timings on hidden-test-shaped inputs (Python 3.13, this machine):
  capacity DP `N=150, W=8000` 104 ms; value DP `N=500, values 1–4` 6 ms
  (16× faster than the plain loop baseline); `N=20000, W=60` 26 ms;
  `N=20000, W=4000` (250 usable) 67 ms; meet-in-the-middle `N=30` 51 ms;
  1,500 tiny cases 19 ms total; 15,000-item take-all 13 ms.
- Exactness: 250 random small cases vs brute force, 300 randomized
  grouped-DP cases vs textbook loops, and every regime above vs an
  independent reference — all match.
- Honest caveat: the slowest regimes are the large capacity DPs
  (`N=150, W=8000`, ~104 ms locally) and the `N=30` meet-in-the-middle
  cases (~51 ms); the grader runs ~4–5× slower than a fast laptop, so the
  margin on the 1.5–1.6 s hidden caps is comfortable but not huge, and the
  hidden tests are unseen data — no local number is a promise.

## Run it

```sh
python3 main.py            # reads /input/<id>.in, writes /output/<id>.out
```

`main.py` is the whole entry: single file, stdlib only, deterministic (no
clock, no randomness, no I/O beyond the input/output files), so the two
graded executions produce byte-identical answers.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>

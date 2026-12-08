"""Exact 0/1 knapsack solver (Python 3.13, stdlib only).

Reads the single batch file in /input, writes answers to /output/<id>.out.
(For local runs: MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR override the two
directories, or pass input/output paths as argv[1]/argv[2].)

Input: T, then per case "N W" followed by N lines "weight value".
Output: one line per case, the exact optimal total value.

Every case meets at least one of four bounds (usable = weight <= W):
  (1) n*W <= 2,000,000        -> DP over capacities
  (2) n*total-value <= 2e6    -> DP over values (min weight per value)
  (3) n <= 30                 -> meet in the middle
  (4) total weight <= W       -> take everything
The solver filters unusable and zero-value items, takes the take-all fast
path, then dispatches to the cheapest feasible method. (No dominance
pruning: in 0/1 knapsack a dominated item can still belong to the optimum
together with its dominator, so dropping it is not exact.)

Speed notes: the DP inner loops are plain descending loops (no per-item
list allocations -- that beats map/comprehension variants on CPython).
Items sharing a weight (capacity DP) or a value (value DP) are grouped:
taking j of a group adds the sum of its j best values / j smallest
weights, a concave/convex prefix sum, so the group transition is a
max/min-plus convolution with a concave/convex sequence, whose argmax is
monotone -- computed by divide and conquer in O(W log W) per group
instead of O(k*W) for a group of k items.
"""

import os
import sys
from bisect import bisect_right

CAP_LIMIT = 2000000


def _dc_max(f, S, k, g, tlo, thi, ulo, uhi):
    """Divide-and-conquer max-plus convolution: g[t] = max_u f[u]+S[t-u].

    u ranges over [max(ulo, t-k), min(uhi, t)]; argmax is nondecreasing in
    t because S is concave, so the search window narrows as we recurse.
    """
    if tlo > thi:
        return
    mid = (tlo + thi) // 2
    lo = ulo if ulo > mid - k else mid - k
    hi = uhi if uhi < mid else mid
    best = -1
    bestu = lo
    for u in range(lo, hi + 1):
        v = f[u] + S[mid - u]
        if v > best:
            best = v
            bestu = u
    g[mid] = best
    _dc_max(f, S, k, g, tlo, mid - 1, ulo, bestu)
    _dc_max(f, S, k, g, mid + 1, thi, bestu, uhi)


def _dc_min(f, T, k, g, tlo, thi, ulo, uhi):
    """Divide-and-conquer min-plus convolution: g[t] = min_u f[u]+T[t-u].

    T convex => argmin nondecreasing in t. f entries may be INF (a large
    int); min still works, and INF + T stays above any real weight.
    """
    if tlo > thi:
        return
    mid = (tlo + thi) // 2
    lo = ulo if ulo > mid - k else mid - k
    hi = uhi if uhi < mid else mid
    best = None
    bestu = lo
    for u in range(lo, hi + 1):
        v = f[u] + T[mid - u]
        if best is None or v < best:
            best = v
            bestu = u
    g[mid] = best
    _dc_min(f, T, k, g, tlo, mid - 1, ulo, bestu)
    _dc_min(f, T, k, g, mid + 1, thi, bestu, uhi)


def _cap_group(dp, w, S, W):
    """One weight-group transition: S[j] = sum of the group's j best values."""
    k = len(S) - 1
    ndp = dp[:]
    for r in range(w):
        if r > W:
            break
        m = (W - r) // w + 1
        f = dp[r::w]
        g = [0] * m
        _dc_max(f, S, k, g, 0, m - 1, 0, m - 1)
        ndp[r::w] = g
    return ndp


def _val_group(dp, v, T):
    """One value-group transition: T[j] = sum of the group's j smallest weights."""
    k = len(T) - 1
    V = len(dp) - 1
    ndp = dp[:]
    for r in range(v):
        if r > V:
            break
        m = (V - r) // v + 1
        f = dp[r::v]
        g = [0] * m
        _dc_min(f, T, k, g, 0, m - 1, 0, m - 1)
        ndp[r::v] = g
    return ndp


def cap_dp(items, W):
    """DP over capacities: dp[c] = best value with weight at most c."""
    dp = [0] * (W + 1)
    # Group by weight; a large group goes through the D&C transition.
    groups = {}
    for w, v in items:
        groups.setdefault(w, []).append(v)
    thr = 2 * (W + 1).bit_length() + 4
    for w, vals in groups.items():
        if len(vals) > thr:
            vals.sort(reverse=True)
            S = [0]
            s = 0
            for v in vals:
                s += v
                S.append(s)
            dp = _cap_group(dp, w, S, W)
        else:
            for v in vals:
                for c in range(W, w - 1, -1):
                    nv = dp[c - w] + v
                    if nv > dp[c]:
                        dp[c] = nv
    return dp[W]


def val_dp(items, W, V):
    """DP over values: dp[x] = min weight achieving value x (INF if none)."""
    INF = W + 1
    dp = [INF] * (V + 1)
    dp[0] = 0
    groups = {}
    for w, v in items:
        groups.setdefault(v, []).append(w)
    thr = 2 * (V + 1).bit_length() + 4
    for v, ws in groups.items():
        if len(ws) > thr:
            ws.sort()
            T = [0]
            s = 0
            for w in ws:
                s += w
                T.append(s)
            dp = _val_group(dp, v, T)
        else:
            for w in ws:
                for x in range(V, v - 1, -1):
                    nw = dp[x - v] + w
                    if nw < dp[x]:
                        dp[x] = nw
    for x in range(V, -1, -1):
        if dp[x] <= W:
            return x
    return 0


def mitm(items, W):
    """Meet in the middle, both halves subset-enumerated and pruned."""
    n = len(items)
    h = n // 2
    right = [(0, 0)]
    for w, v in items[h:]:
        right += [(pw + w, pv + v) for pw, pv in right if pw + w <= W]
    right.sort()
    rw = []
    rv = []
    best = -1
    for pw, pv in right:
        if pv > best:
            best = pv
            rw.append(pw)
            rv.append(pv)
    left = [(0, 0)]
    for w, v in items[:h]:
        left += [(pw + w, pv + v) for pw, pv in left if pw + w <= W]
    ans = 0
    for pw, pv in left:
        i = bisect_right(rw, W - pw) - 1
        if i >= 0:
            t = pv + rv[i]
            if t > ans:
                ans = t
    return ans


def frontier(items, W):
    """Pareto-frontier DP (fallback): keep only (weight, value) pairs no
    other pair beats. Used only if no bound's method applies."""
    pairs = [(0, 0)]
    for w, v in items:
        cand = [(pw + w, pv + v) for pw, pv in pairs if pw + w <= W]
        if not cand:
            continue
        merged = sorted(pairs + cand)
        kept = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                best = pv
                kept.append((pw, pv))
        pairs = kept
    return pairs[-1][1] if pairs else 0


def solve_case(items, W, tw, tv):
    """items: usable, positive-value (weight, value) pairs; tw/tv totals."""
    if tw <= W:
        return tv
    n = len(items)
    if n == 0:
        return 0
    if n == 1:
        return items[0][1]
    V = 0
    for _, v in items:
        V += v
    nW = n * W
    nV = n * V
    choice = -1
    cost = None
    if nW <= CAP_LIMIT:
        choice = 0
        cost = nW
    if nV <= CAP_LIMIT and (cost is None or nV < cost):
        choice = 1
        cost = nV
    if n <= 30:
        # subset generation + sort + bisect; the +3000 is the fixed overhead
        # so tiny cases prefer the (cheaper) DP instead.
        mc = (1 << (n // 2)) * 32 + 3000
        if cost is None or mc < cost:
            choice = 2
            cost = mc
    if choice == 0:
        return cap_dp(items, W)
    if choice == 1:
        return val_dp(items, W, V)
    if choice == 2:
        return mitm(items, W)
    return frontier(items, W)


def solve_data(data):
    nums = list(map(int, data.split()))
    p = 0
    T = nums[0]
    p = 1
    out = []
    append = out.append
    for _ in range(T):
        N = nums[p]
        W = nums[p + 1]
        p += 2
        end = p + 2 * N
        raw = nums[p:end]
        p = end
        items = []
        tw = 0
        tv = 0
        ia = items.append
        ws = raw[0::2]
        vs = raw[1::2]
        for w, v in zip(ws, vs):
            if w <= W and v:
                ia((w, v))
                tw += w
                tv += v
        append(solve_case(items, W, tw, tv))
    return "\n".join(map(str, out)) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        os.makedirs(out_dir, exist_ok=True)
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as f:
                data = f.read()
            text = solve_data(data)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
                f.write(text.encode())
        return
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            data = f.read()
        text = solve_data(data)
        if len(sys.argv) > 2:
            with open(sys.argv[2], "wb") as f:
                f.write(text.encode())
        else:
            sys.stdout.write(text)
        return
    data = sys.stdin.buffer.read()
    sys.stdout.write(solve_data(data))


if __name__ == "__main__":
    main()

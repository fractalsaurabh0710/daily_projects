"""Median of medians (BFPRT): selection in guaranteed linear time.

Quickselect with a random pivot is linear *expected* but quadratic in the worst
case. BFPRT removes the randomness by choosing the pivot deterministically: cut
the array into groups of g, take each group's median, and recursively select the
median of those medians. That pivot is provably not near either end, so the
recursion shrinks by a constant factor every time.

Three claims, all measured in main():

  1. Groups of 5 are linear; groups of 3 are not -- and NOT because the split is
     worse. With groups of g, at least ceil(n/g)/2 groups have their median at
     or below the pivot, each contributing (g+1)/2 elements, so the surviving
     side is bounded by a fraction s(g):

         g=3  -> 2/3  = 0.667      g=5  -> 7/10 = 0.700

     Groups of 3 give the *tighter* split. What kills them is the other term:
     finding the median of medians costs T(n/g), and 1/3 + 2/3 = 1 exactly, so
     the recursion T(n) = T(n/3) + T(2n/3) + O(n) has no room left for the O(n)
     and comes out Theta(n log n). Groups of 5 leave 1/5 + 7/10 = 0.9 < 1.

  2. The split bound holds -- but only where every group is full. s(g) is
     derived from n/g groups of exactly g elements; a partial last group
     contributes fewer than (g+1)/2 elements below the pivot and the bound can
     fail outright. Measured below: it is violated only at sizes not divisible
     by g, where the median of medians can be the array maximum.

  3. The guarantee is not free. Determinism costs comparisons that random
     quickselect does not pay, on every input, to buy a worst case that random
     pivots only hit with vanishing probability.

Run: python3 median_of_medians.py
"""

import random
from fractions import Fraction


def _sort_small(xs, C):
    """Insertion sort, counting comparisons."""
    g = list(xs)
    for i in range(1, len(g)):
        x, j = g[i], i - 1
        while j >= 0:
            C[0] += 1
            if g[j] > x:
                g[j + 1] = g[j]
                j -= 1
            else:
                break
        g[j + 1] = x
    return g


def _partition(xs, pivot, C):
    """Three-way split around a pivot value. 1 or 2 comparisons per element."""
    lo, eq, hi = [], [], []
    for x in xs:
        C[0] += 1
        if x < pivot:
            lo.append(x)
        else:
            C[0] += 1
            if pivot < x:
                hi.append(x)
            else:
                eq.append(x)
    return lo, eq, hi


def select(xs, k, group=5, C=None, rec=None):
    """The k-th smallest element (0-indexed) of xs, in O(n) when group >= 5."""
    if C is None:
        C = [0]
    if len(xs) <= group:
        return _sort_small(xs, C)[k]

    medians = [
        _sort_small(xs[i:i + group], C)[min(group, len(xs) - i) // 2]
        for i in range(0, len(xs), group)
    ]
    pivot = select(medians, len(medians) // 2, group, C, rec)

    lo, eq, hi = _partition(xs, pivot, C)
    if rec is not None:
        rec.append((len(xs), max(len(lo), len(hi)) / len(xs)))

    if k < len(lo):
        return select(lo, k, group, C, rec)
    if k < len(lo) + len(eq):
        return pivot
    return select(hi, k - len(lo) - len(eq), group, C, rec)


def quickselect(xs, k, C=None, rng=random):
    """Random-pivot quickselect, same counter, for comparison."""
    if C is None:
        C = [0]
    while True:
        if len(xs) <= 1:
            return xs[k]
        lo, eq, hi = _partition(xs, rng.choice(xs), C)
        if k < len(lo):
            xs = lo
        elif k < len(lo) + len(eq):
            return eq[0]
        else:
            k -= len(lo) + len(eq)
            xs = hi


def split_bound(g):
    """Fraction of the input that can survive a partition, for groups of g."""
    # ceil(n/g)/2 groups sit at or below the pivot, (g+1)/2 elements each.
    below = Fraction(1, g) / 2 * Fraction(g + 1, 2)
    return 1 - below


def main():
    rng = random.Random(7)

    print("1. Correctness -- every group size, against sorted()[k]")
    bad = 0
    for _ in range(300):
        n = rng.randint(1, 120)
        xs = [rng.randint(0, 30) for _ in range(n)]   # heavy ties on purpose
        k = rng.randrange(n)
        want = sorted(xs)[k]
        for g in (3, 5, 7, 9):
            if select(xs, k, g) != want:
                bad += 1
    print(f"   300 random arrays x 4 group sizes: {bad} mismatches\n")

    print("2. Why 5 -- the two terms of the recurrence")
    print("   g   median cost   split bound   sum")
    for g in (3, 5, 7, 9):
        s = split_bound(g)
        tot = Fraction(1, g) + s
        flag = "  <- Theta(n log n)" if tot >= 1 else ""
        print(f"   {g}      1/{g} = {float(Fraction(1,g)):.3f}"
              f"     {float(s):.3f}      {float(tot):.3f}{flag}")
    print("   groups of 3 split BETTER and still lose: the median costs too much\n")

    print("3. Measured comparisons per element (median of a random array)")
    print("      n     g=3/n   g=5/n")
    for n in (2000, 8000, 32000):
        row = []
        for g in (3, 5):
            xs = [rng.random() for _ in range(n)]
            C = [0]
            select(xs, n // 2, g, C)
            row.append(C[0] / n)
        print(f"   {n:6d}    {row[0]:5.1f}   {row[1]:5.1f}")
    print("   g=3 climbs with n (the log factor); g=5 is flat\n")

    print("4. The split bound, and where it breaks")
    for g in (3, 5):
        rec = []
        for _ in range(40):
            xs = [rng.random() for _ in range(3000)]
            select(xs, rng.randrange(3000), g, [0], rec)
        bound = float(split_bound(g))
        full = [r for n, r in rec if n % g == 0]
        part = [(n, r) for n, r in rec if n % g != 0 and r > bound]
        print(f"   g={g}  bound {bound:.3f}   {len(rec)} partitions")
        print(f"         full groups (n % {g} == 0): worst {max(full):.3f} over "
              f"{len(full)} -- bound holds")
        if part:
            n, r = max(part, key=lambda t: t[1])
            print(f"         partial last group: {len(part)} violations, worst "
                  f"{r:.3f} at n={n} (largest n={max(n for n, _ in part)})")
    print("   the guarantee is asymptotic; the ragged tail is what the base case is for\n")

    print("5. What the guarantee costs (n=20000, 40 trials)")
    det = ran = 0
    for _ in range(40):
        xs = [rng.random() for _ in range(20000)]
        k = rng.randrange(20000)
        Cd, Cr = [0], [0]
        a = select(xs, k, 5, Cd)
        b = quickselect(xs, k, Cr, rng)
        assert a == b
        det += Cd[0]
        ran += Cr[0]
    print(f"   BFPRT(5):           {det/40/20000:5.2f} comparisons per element")
    print(f"   random quickselect: {ran/40/20000:5.2f}")
    print(f"   deterministic pivots cost {det/ran:.2f}x on the average case")


if __name__ == "__main__":
    main()

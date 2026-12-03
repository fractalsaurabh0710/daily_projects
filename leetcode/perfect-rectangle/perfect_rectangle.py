"""LeetCode 391 - Perfect Rectangle.

Given axis-aligned rectangles as (x1, y1, x2, y2), decide whether they tile
their bounding box exactly: no gap, no overlap.

The O(n log n) answer is two conditions checked together:

  area   -- the areas sum to the bounding box's area
  corner -- toggling all four corners of every rectangle into a set leaves
            exactly the four corners of the bounding box

Neither condition is sufficient alone, and this file goes looking for the
configurations that prove it rather than taking that on trust.
"""

import random
from collections import Counter


def checks(rects):
    """Return (area_ok, corner_ok) for the two cheap conditions."""
    X1 = min(r[0] for r in rects)
    Y1 = min(r[1] for r in rects)
    X2 = max(r[2] for r in rects)
    Y2 = max(r[3] for r in rects)
    area = 0
    corners = set()
    for x1, y1, x2, y2 in rects:
        area += (x2 - x1) * (y2 - y1)
        for p in ((x1, y1), (x1, y2), (x2, y1), (x2, y2)):
            corners ^= {p}          # toggle: an interior corner is shared evenly
    hull = {(X1, Y1), (X1, Y2), (X2, Y1), (X2, Y2)}
    return area == (X2 - X1) * (Y2 - Y1), corners == hull


def is_perfect(rects):
    """The real solution: both conditions, O(n log n)."""
    area_ok, corner_ok = checks(rects)
    return area_ok and corner_ok


def brute_force(rects):
    """Ground truth. Compress coordinates and count coverage of every
    elementary cell; the cells exactly fill the bounding box, so the tiling is
    perfect iff each one is covered once."""
    xs = sorted({v for r in rects for v in (r[0], r[2])})
    ys = sorted({v for r in rects for v in (r[1], r[3])})
    for i in range(len(xs) - 1):
        cx = (xs[i] + xs[i + 1]) / 2
        for j in range(len(ys) - 1):
            cy = (ys[j] + ys[j + 1]) / 2
            n = sum(1 for x1, y1, x2, y2 in rects
                    if x1 < cx < x2 and y1 < cy < y2)
            if n != 1:
                return False
    return True


# --- random configurations -------------------------------------------------
# Random rectangles are almost never a perfect tiling, so start from one that
# is -- a guillotine split of a box -- and then break it in small ways.

def tiling(x1, y1, x2, y2, rng, depth=0):
    if depth >= 3 or rng.random() < 0.25 or (x2 - x1 < 2 and y2 - y1 < 2):
        return [(x1, y1, x2, y2)]
    if x2 - x1 >= 2 and (y2 - y1 < 2 or rng.random() < 0.5):
        c = rng.randrange(x1 + 1, x2)
        return (tiling(x1, y1, c, y2, rng, depth + 1)
                + tiling(c, y1, x2, y2, rng, depth + 1))
    c = rng.randrange(y1 + 1, y2)
    return (tiling(x1, y1, x2, c, rng, depth + 1)
            + tiling(x1, c, x2, y2, rng, depth + 1))


def perturb(rects, rng):
    rects = list(rects)
    for _ in range(rng.randrange(0, 3)):
        if len(rects) < 2:
            break
        i = rng.randrange(len(rects))
        kind = rng.choice(("dup", "shift", "resize", "drop"))
        if kind == "dup":
            rects[i] = rects[rng.randrange(len(rects))]
        elif kind == "drop":
            rects.pop(i)
        else:
            x1, y1, x2, y2 = rects[i]
            d = rng.choice((-1, 1))
            if rng.random() < 0.5:
                x1, x2 = (x1 + d, x2 + d) if kind == "shift" else (x1, x2 + d)
            else:
                y1, y2 = (y1 + d, y2 + d) if kind == "shift" else (y1, y2 + d)
            if x1 < x2 and y1 < y2:
                rects[i] = (x1, y1, x2, y2)
    return rects


def survey(trials=20000, seed=391):
    rng = random.Random(seed)
    tally = Counter()
    witness = {}
    for _ in range(trials):
        rects = perturb(tiling(0, 0, rng.randrange(2, 7), rng.randrange(2, 7), rng), rng)
        if not rects:
            continue
        truth = brute_force(rects)
        area_ok, corner_ok = checks(rects)
        assert (area_ok and corner_ok) == truth, rects
        tally["cases"] += 1
        tally["perfect"] += truth
        if area_ok and not truth:
            tally["area alone wrong"] += 1
            witness.setdefault("area", rects)
        if corner_ok and not truth:
            tally["corner alone wrong"] += 1
            witness.setdefault("corner", rects)
    return tally, witness


if __name__ == "__main__":
    # LeetCode's own examples.
    assert is_perfect([(1, 1, 3, 3), (3, 1, 4, 2), (3, 2, 4, 4), (1, 3, 2, 4), (2, 3, 3, 4)])
    assert not is_perfect([(1, 1, 2, 3), (1, 3, 2, 4), (3, 1, 4, 2), (3, 2, 4, 4)])
    assert not is_perfect([(1, 1, 3, 3), (3, 1, 4, 2), (1, 3, 2, 4), (2, 2, 4, 4)])

    tally, witness = survey()
    print(f"{tally['cases']} random configurations, "
          f"{tally['perfect']} of them perfect tilings")
    print("both conditions agree with brute force on every one")
    for name in ("area", "corner"):
        n = tally[f"{name} alone wrong"]
        print(f"\n{name} condition alone: passes but the tiling is broken "
              f"{n} times ({100 * n / tally['cases']:.1f}%)")
        if name in witness:
            print(f"  witness: {witness[name]}")
            print(f"  brute force: {brute_force(witness[name])}, "
                  f"(area_ok, corner_ok) = {checks(witness[name])}")

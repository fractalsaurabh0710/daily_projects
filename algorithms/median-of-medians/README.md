# Median of Medians

Selection — the k-th smallest element — in guaranteed linear time, with no
randomness. Quickselect with a random pivot is linear *expected* but quadratic
in the worst case; BFPRT picks the pivot deterministically by cutting the array
into groups of five, taking each group's median, and recursively selecting the
median of those.

## Run

    python3 median_of_medians.py

No dependencies. Correctness is checked against `sorted()[k]` on 300 random
arrays with heavy ties, for group sizes 3, 5, 7 and 9.

## Why five

The usual answer is "groups of three aren't linear", which is true and
misleading: groups of three give the *better* split. With groups of `g`, at
least half the group medians sit below the pivot, so the surviving side is
bounded by `s(3) = 2/3` against `s(5) = 7/10`.

What sinks groups of three is the other term. Finding the median of the medians
costs `T(n/g)`, and the recursion only closes if `1/g + s(g) < 1`:

| g | median cost | split bound | sum  |
|---|-------------|-------------|------|
| 3 | 0.333       | 0.667       | 1.000 |
| 5 | 0.200       | 0.700       | 0.900 |

At `g = 3` the two terms consume the whole array and leave nothing for the
partition's own `O(n)`, so `T(n) = T(n/3) + T(2n/3) + O(n)` comes out
`Theta(n log n)`. Measured comparisons per element confirm it: `g=3` climbs
10.8 → 11.8 → 12.4 as n goes 2,000 → 8,000 → 32,000, while `g=5` is flat at
9.2 → 9.7 → 9.8.

## The bound is asymptotic, and the tail breaks it

`s(g)` is derived from `n/g` groups of *exactly* `g` elements. A partial last
group contributes fewer than `(g+1)/2` elements below the pivot, and then the
bound can fail outright — at `n=7` with `g=5` the median of medians can be the
array maximum, splitting 6/1.

Across 3,263 partitions at `g=5`: every one of the 582 whose input divided
evenly into full groups held the bound, touching 0.700 exactly and never
passing it. All 312 violations had a partial last group, and the largest
occurred at `n=36`. Same shape at `g=3`: 0.667 exactly on full groups, worst
violation 0.800, nothing above `n=28`. The guarantee arrives once the groups
are full, which is what the base case that sorts outright is there for.

## What it costs

Determinism is not free. On random input at n=20,000, BFPRT(5) spends 9.68
comparisons per element against random quickselect's 4.18 — 2.32x on every
input, bought to remove a worst case that random pivots essentially never hit.

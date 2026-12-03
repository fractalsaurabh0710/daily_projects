# Perfect Rectangle (LeetCode 391)

Do a set of axis-aligned rectangles tile their bounding box exactly — no gap,
no overlap? The O(n log n) answer is two cheap conditions:

- **area** — the rectangle areas sum to the area of the bounding box
- **corner** — toggle all four corners of every rectangle into a set
  (`corners ^= {p}`); what survives must be exactly the four corners of the
  bounding box

An interior corner is shared by an even number of rectangles in a perfect
tiling, so it cancels; the hull corners are touched once each and remain.

## Run

```
python3 perfect_rectangle.py
```

It checks LeetCode's three examples, then generates 20,000 random
configurations and compares the two-condition answer against brute force
(coordinate compression, then a coverage count on every elementary cell).
Random rectangles are essentially never a tiling, so each case starts as a
guillotine split of a box — perfect by construction — and is then broken by
up to two small edits: duplicate a tile, shift one by 1, grow one edge, drop
one. That keeps 57% of the cases perfect and puts the rest just barely wrong,
which is where the interesting failures live.

## The interesting part

Both conditions are necessary, neither is sufficient, and the run searches for
the witnesses instead of asserting that:

- **area alone** passes on a broken tiling 7.3% of the time, because an
  overlap and a gap of equal size cancel in the sum. The witness found is
  `(0,0,1,5)` and `(0,4,1,5)`, which double-cover one unit square, next to a
  gap of exactly one unit square.
- **corner alone** passes 0.1% of the time — far stronger in practice, and the
  way to fool it is multiplicity. The witness is the same `1x1` rectangle
  listed three times: an odd number of copies toggles its corners to *present*,
  so the corner set is indistinguishable from a single clean tile while the
  area is counted three times.

So the two conditions fail in opposite directions. Area is blind to where the
coverage is, corner is blind to how much of it there is, and the asymmetry in
how often each is fooled (7.3% against 0.1%) is a measurement, not a guess.

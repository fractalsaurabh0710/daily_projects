# Timsort from Spec

Timsort written out from its specification in pure Python — natural run
detection, `minrun`, binary insertion sort, and the `merge_collapse` stack
discipline — with every comparison counted and checked against `sorted`.

## Running it

    python3 timsort.py

No dependencies. It verifies itself first (400 random lists, plus 3000 records
with ties to prove stability), then prints the measurements.

## What the numbers say

At n = 20,000, where the information-theoretic bound is 256,909 comparisons:

| input | timsort | plain mergesort |
| --- | --- | --- |
| random | 259,637 | 260,889 |
| sorted | 19,999 | 139,216 |
| reversed | 19,999 | 148,016 |
| sorted, 1% swapped | 195,274 | 215,873 |
| 8 sorted chunks | 79,990 | 169,207 |

On random data timsort is mergesort plus 1%, which is the whole bargain: it
pays a little to detect structure, and when there is any it stops sorting
almost entirely. A reversed array costs `n - 1` comparisons, the same as a
sorted one, because a descending run is detected and reversed in place — and
it must be *strictly* descending, or reversing it would reorder equal
elements and the sort would no longer be stable.

## The interesting part

`merge_collapse` decides when to merge by looking at the top *three* entries of
the run stack, but the invariant it is maintaining is a statement about *all*
of them: `len[i] > len[i+1] + len[i+2]`, everywhere. Those are not the same
claim, and the published counterexample replays here:

    [120, 80, 25, 20, 30] -> invariant broken at [120, 80, 45, 30]

80 is not greater than 45 + 30, and nothing in the loop will ever look at that
pair again — the next push only ever inspects the top. `replay()` runs the
stack machine on run lengths alone, with no data at all, which is what makes
the search cheap: 13 of 200,000 random run-length sequences break the
invariant, the smallest found needing six runs and 317 elements in total.

That gap is why CPython now sizes the pending-runs stack from above rather
than from the invariant, and why `sort()` from 3.11 on uses a different merge
policy (powersort) instead of this collapse rule. The sort here keeps the
classic rule, and checks after every push that the invariant held — on all six
inputs above, it did.

# benford

Tests a stream of numbers against Benford's first-digit law. Reads numbers out
of stdin or the named files, scores the leading digits with chi-square and
Nigrini's MAD, and reports how many decades the data spans.

```sh
find . -type f -printf '%s\n' | python3 benford.py   # real data
python3 benford.py ledger.csv
python3 benford.py --selftest                        # the measurements below
```

Zero dependencies, standard library only.

## The spread precondition is necessary and nowhere near sufficient

Benford's law is usually hedged with "the data has to span several orders of
magnitude", which invites reading the spread as the test's one precondition.
The sweep in `--selftest` shows the first half of that: lognormal samples go
from MAD 0.1126 at sigma=0.2 (0.7 decades) to 0.0041 at sigma=1.0 (3.4
decades), crossing from nonconformity to close conformity somewhere in between.

Then uniform samples break the reading:

| sample              | decades | chi2    | MAD    |
| ------------------- | ------- | ------- | ------ |
| `uniform(1, 10)`    | 1.0     | 15947.7 | 0.0595 |
| `uniform(1, 1000)`  | 3.0     | 16081.7 | 0.0596 |
| `uniform(1, 1e6)`   | 4.4     | 15648.5 | 0.0592 |

The MAD does not move. Widening the span by four decades changes nothing,
because a uniform distribution on `[1, 10^k)` is flat at 1/9 per digit for
every k: each decade inside it is internally uniform and so contributes a flat
1/9 of its own, and a weighted average of flat distributions is still flat.
What the law actually needs is for the *logarithm* to be spread smoothly, which
is why the lognormal gets there and the uniform never does. So the tool prints
the decade count as a diagnostic and only suppresses its verdict below 2
decades, where a failure is uninformative rather than suspicious.

## Two smaller things

The leading digit is read from the source literal, never from the float it
parses to. `1e23` has no exact double — the nearest is 99999999999999991611392
— so reading the digit off the float files it under 9, and every exact power of
ten past `2**53` is misfiled the same way. Both behaviours are pinned in the
assertions.

The chi-square p-value is exact rather than numerically integrated. The
first-digit test has 8 degrees of freedom, and for even dof the upper tail
terminates after dof/2 terms: `exp(-x/2) * sum (x/2)^i / i!`. Four terms,
checked against the published critical value (15.507 → 0.0500).

## A caveat the tool will show you

Run it on this repo's own file sizes and it reports nonconformity at chi2 =
33.2. That is 147 files: chi-square scales with n, so at small n the test is
dominated by sampling noise. The statistic is for thousands of values, not
hundreds.

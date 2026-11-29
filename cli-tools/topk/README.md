# topk

The most frequent lines in a stream, in one pass and fixed memory.

```
$ cat access.log | python3 topk.py -k 64 -n 10
$ python3 topk.py --selftest
```

`sort | uniq -c | sort -rn` has to hold every distinct line before it can name
the commonest one. Misra-Gries holds `k` counters, whatever the stream is. When
a new line arrives and no counter is free, every counter is decremented and the
new line is dropped — that one step is the entire algorithm, and it is what the
reported counts pay for: they are **underestimates**, never overestimates.

The bound falls straight out of the step. Each round accounts for `k+1`
occurrences of the stream (one per counter, plus the dropped line), so after
`d` rounds `d*(k+1) <= n`, and nothing is undercounted by more than `n/(k+1)`.
Which means anything occurring more often than that *cannot* have been
decremented to zero: no heavy hitter is ever missed.

## What the selftest measures

200,000 lines over a Zipf(1.1) vocabulary, 14,254 distinct, true top counts
29492, 13545, 8599, 6373, 4842:

| k | top-10 recall | provable | rounds | bound n/(k+1) | max undercount |
|---|---|---|---|---|---|
| 12 | 3/10 | 1 | 14208 | 15384.6 | 14208 |
| 20 | 3/10 | 2 | 8241 | 9523.8 | 8241 |
| 50 | 10/10 | 6 | 2945 | 3921.6 | 2945 |
| 200 | 10/10 | — | 575 | 995.0 | 575 |
| 1000 | 10/10 | — | 78 | 199.8 | 78 |

Two things are worth noticing. The guarantee is **vacuous at small k** — at
`k=12` the threshold is 15385 and only the single top line clears it, so losing
7 of the top 10 is the algorithm working as specified, not failing. And the
measured undercount equals the round count *exactly* at every k, because some
counter is alive for every round and eats every decrement.

At `k=50` recall is already perfect while only 6 lines are provably heavy, so
the counters are a candidate set rather than an answer. The tool marks that
distinction: counts at or below the error bound print with a `?`, and
confirming one needs a second pass.

Zero dependencies, standard library only.

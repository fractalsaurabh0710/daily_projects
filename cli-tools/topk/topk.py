#!/usr/bin/env python3
"""topk - the most frequent lines in a stream, in one pass and fixed memory.

`sort | uniq -c | sort -rn` needs every distinct line in memory (or on disk)
before it can name the commonest one. Misra-Gries needs k counters, whatever
the stream. The price is that the counts it reports are *underestimates* --
and the whole algorithm is the one step that pays it: when a new line arrives
with no counter free, every counter is decremented and the new line is dropped.

That step accounts for k+1 occurrences of the stream per round, so after d
rounds d*(k+1) <= n, which bounds the undercount by n/(k+1) -- and therefore
any line occurring more than n/(k+1) times cannot have been decremented to
zero. No heavy hitter is ever missed. The converse does not hold: a survivor
may be a passenger that happened to arrive late, so the counters are a
*candidate set*, not an answer, and anything near the threshold needs a second
pass to confirm.
"""

import argparse
import collections
import random
import sys


def misra_gries(stream, k):
    """One pass over `stream` keeping at most k counters.

    Returns (counters, decrement_rounds, n). For every item x,
        true(x) - decrement_rounds <= counters.get(x, 0) <= true(x)
    and decrement_rounds <= n / (k + 1).
    """
    counters = {}
    rounds = 0
    n = 0
    for item in stream:
        n += 1
        if item in counters:
            counters[item] += 1
        elif len(counters) < k:
            counters[item] = 1
        else:
            rounds += 1
            for key in list(counters):
                counters[key] -= 1
                if counters[key] == 0:
                    del counters[key]
    return counters, rounds, n


def zipf_stream(n, vocab, alpha, rng):
    weights = [1.0 / (i + 1) ** alpha for i in range(vocab)]
    total = sum(weights)
    cum, acc = [], 0.0
    for w in weights:
        acc += w / total
        cum.append(acc)
    names = ["item%05d" % i for i in range(vocab)]
    return rng.choices(names, cum_weights=cum, k=n)


def selftest():
    rng = random.Random(20261129)
    n, vocab, alpha, top = 200_000, 20_000, 1.1, 10
    stream = zipf_stream(n, vocab, alpha, rng)
    exact = collections.Counter(stream)
    truth = [item for item, _ in exact.most_common(top)]

    print("stream: %d lines, %d distinct, Zipf alpha=%.1f" % (n, len(exact), alpha))
    print("exact top-%d needs %d counters; recall = share of them found\n" % (top, len(exact)))
    print("%6s %8s %9s %10s %12s %10s" % (
        "k", "recall", "rounds", "bound", "max under", "passengers"))
    for k in (12, 20, 50, 200, 1000):
        counters, rounds, total = misra_gries(stream, k)
        survivors = [i for i, _ in sorted(counters.items(), key=lambda kv: -kv[1])]
        found = sum(1 for t in truth if t in counters)
        under = max(exact[i] - c for i, c in counters.items())
        # survivors that are not actually above the undercount threshold
        thresh = total / (k + 1)
        passengers = sum(1 for i in counters if exact[i] <= thresh)
        print("%6d %7d/%d %9d %10.1f %12d %10d" % (
            k, found, top, rounds, thresh, under, passengers))
        assert under <= rounds, "undercount exceeded the decrement rounds"
        assert rounds <= total / (k + 1) + 1e-9, "too many decrement rounds"
        for item in truth:
            if exact[item] > thresh:
                assert item in counters, "lost a provable heavy hitter"
        del survivors

    print("\nmemory: k counters versus %d dict entries for the exact count" % len(exact))
    print("all bounds held: undercount <= rounds <= n/(k+1), no heavy hitter lost")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-k", type=int, default=64, help="counters to keep (default 64)")
    ap.add_argument("-n", type=int, default=10, help="lines to report (default 10)")
    ap.add_argument("--selftest", action="store_true", help="run the measured demo")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return
    if args.k < 1:
        ap.error("-k must be at least 1")

    counters, rounds, n = misra_gries(
        (line.rstrip("\n") for line in sys.stdin), args.k)
    if n == 0:
        print("empty stream", file=sys.stderr)
        return
    thresh = n / (args.k + 1)
    print("# %d lines, %d counters, undercount <= %d (bound %.1f)"
          % (n, args.k, rounds, thresh), file=sys.stderr)
    ranked = sorted(counters.items(), key=lambda kv: (-kv[1], kv[0]))
    for item, count in ranked[:args.n]:
        mark = " " if count > thresh else "?"
        print("%8d%s %s" % (count, mark, item))
    if any(c <= thresh for _, c in ranked[:args.n]):
        print("# '?' marks counts at or below the error bound: candidates only",
              file=sys.stderr)


if __name__ == "__main__":
    main()

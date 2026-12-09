"""LeetCode 753 -- Cracking the Safe.

The safe opens when the last k digits typed match the password, so a typing
sequence of length L exposes exactly L - k + 1 windows of width k.  All n**k
passwords must appear among them, hence L >= n**k + k - 1, and that bound is
tight: the answer is a de Bruijn sequence B(n, k).

Nodes of the de Bruijn graph are the (k-1)-digit strings, and an edge labelled
d goes from v to (v + d)[1:].  Each node has in-degree and out-degree n, so an
Eulerian circuit exists and walks every one of the n**k edges once -- which is
precisely a typing sequence that shows every password exactly once.
"""

from itertools import product
from random import Random


def crack_safe(n, k):
    """Hierholzer's algorithm: an Eulerian circuit of the de Bruijn graph."""
    digits = [str(d) for d in range(n)]
    start = "0" * (k - 1)
    used = {}                      # node -> how many of its n edges are spent
    stack = [(start, None)]        # (node, digit label of the edge taken into it)
    out = []
    while stack:
        node, via = stack[-1]
        d = used.get(node, 0)
        if d < n:
            used[node] = d + 1
            stack.append(((node + digits[d])[1:], digits[d]))
        else:
            stack.pop()
            if via is not None:
                out.append(via)    # post-order: edges come out backwards
    return start + "".join(reversed(out))


def crack_safe_greedy(n, k, rng=None):
    """Martin's rule: keep appending the largest digit that makes a new window.

    With `rng` supplied the choice among the still-unused digits is random
    instead, which is the same algorithm minus the one thing that makes it work.
    Returns the sequence, which may be a dead end rather than a full solution.
    """
    seq = "0" * (k - 1)
    seen = set()
    while True:
        options = [str(d) for d in range(n) if (seq + str(d))[-k:] not in seen]
        if not options:
            return seq
        d = rng.choice(options) if rng else options[-1]
        seen.add((seq + d)[-k:])
        seq += d


def windows(seq, k):
    return {seq[i:i + k] for i in range(len(seq) - k + 1)}


def opens_safe(seq, n, k):
    return len(windows(seq, k)) == n ** k


def shortest_by_brute_force(n, k):
    """Smallest L for which some string of length L shows every password."""
    digits = "".join(str(d) for d in range(n))
    for length in range(k, n ** k + k):
        for tup in product(digits, repeat=length):
            if opens_safe("".join(tup), n, k):
                return length
    raise AssertionError("unreachable: the de Bruijn sequence is a witness")


def main():
    print("Hierholzer, against the n**k + k - 1 bound")
    for n in range(1, 5):
        for k in range(1, 5):
            if n ** k > 4096:
                continue
            seq = crack_safe(n, k)
            assert opens_safe(seq, n, k), (n, k)
            assert len(seq) == n ** k + k - 1, (n, k, len(seq))
            if (n, k) in {(2, 2), (2, 3), (3, 2), (4, 2), (2, 4), (3, 3)}:
                print(f"  n={n} k={k}  len={len(seq):5d}  {seq if len(seq) < 30 else seq[:26] + '...'}")

    print("\nThe bound is a count of windows, not an estimate -- brute force agrees")
    for n, k in [(2, 2), (2, 3), (3, 2), (2, 4)]:
        best = shortest_by_brute_force(n, k)
        print(f"  n={n} k={k}  shortest found by search = {best:2d}"
              f"   n**k + k - 1 = {n ** k + k - 1:2d}")
        assert best == n ** k + k - 1

    print("\nMartin's greedy: always take the largest digit that still works")
    for n in range(2, 5):
        for k in range(2, 5):
            if n ** k > 4096:
                continue
            seq = crack_safe_greedy(n, k)
            assert opens_safe(seq, n, k) and len(seq) == n ** k + k - 1, (n, k)
    print("  never once stalls, over every (n, k) above -- that is a theorem")

    print("\nSame algorithm, choosing at random among the unused digits")
    rng = Random(753)
    for n, k in [(2, 3), (2, 4), (3, 3), (4, 3), (3, 4)]:
        stuck, shortfall = 0, 0
        trials = 400
        for _ in range(trials):
            seq = crack_safe_greedy(n, k, rng)
            if not opens_safe(seq, n, k):
                stuck += 1
                shortfall += n ** k + k - 1 - len(seq)
        avg = shortfall / stuck if stuck else 0.0
        print(f"  n={n} k={k}  dead-ended {stuck * 100 // trials:3d}% of {trials}"
              f"   missing {avg:6.1f} of {n ** k} passwords when it did")
    print("\n  Greedy is only ever one digit from a dead end; preferring the")
    print("  largest is what keeps the unused edges reachable to the very end.")


if __name__ == "__main__":
    main()

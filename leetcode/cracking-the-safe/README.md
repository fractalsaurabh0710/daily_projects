# Cracking the Safe (LeetCode 753)

A safe opens when the *last* `k` digits typed match its `n`-symbol password.
Find a shortest typing sequence that is guaranteed to open it.

    python3 solution.py

## The reframing

Because only the trailing window counts, a sequence of length `L` exposes
`L - k + 1` passwords — overlapping ones for free. All `n**k` passwords must be
among them, so `L >= n**k + k - 1`, and the problem is whether that is
achievable. It is: build a graph whose nodes are the `(k-1)`-digit strings and
whose edges are the `k`-digit passwords, give it an Eulerian circuit
(Hierholzer), and the circuit *is* the sequence. Every node has in-degree and
out-degree `n`, so the circuit always exists.

## What the run shows

The bound is a counting argument rather than an estimate, so it is checked
rather than asserted: brute force over every string in increasing length finds
nothing shorter than `n**k + k - 1` for the cases small enough to enumerate.

The more interesting measurement is the greedy alternative. Appending the
largest digit that still produces an unseen window also yields a full solution
every time — Martin's algorithm, a theorem, no backtracking. Make that same
greedy pick *randomly* among the digits that still work and it dead-ends on
72–97% of attempts, stranding 2.5 of 8 passwords at `n=2, k=3` and 26 of 81 at
`n=3, k=4`. The algorithm is identical apart from the tie-break, which is the
point: preferring the largest is not an optimisation, it is the entire reason
the walk never paints itself into a corner.

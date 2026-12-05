#!/usr/bin/env python3
"""Timsort written out from the specification, with every comparison counted.

Four parts, in the order the algorithm needs them:

  * natural run detection, reversing strictly descending runs (strictly, or
    the sort stops being stable),
  * minrun, so short runs are extended by binary insertion sort instead of
    leaving the merge stack with hundreds of tiny runs,
  * merge_collapse, the stack discipline that decides *when* to merge,
  * the merges themselves, counted and recorded.

Run this file directly; it checks itself against `sorted` and prints the
measurements described in the README.
"""

import random


def compute_minrun(n):
    """CPython's merge_compute_minrun: the top 6 bits of n, rounded up."""
    r = 0
    while n >= 64:
        r |= n & 1
        n >>= 1
    return n + r


class Sorter:
    def __init__(self, a):
        self.a = a
        self.cmps = 0
        self.stack = []        # (start, length) of each pending run
        self.merges = []       # (left_len, right_len) for every merge done
        self.max_depth = 0
        self.invariant_breaks = 0

    def lt(self, x, y):
        self.cmps += 1
        return x < y

    def count_run(self, lo, hi):
        """Length of the natural run at lo, left ascending."""
        a = self.a
        if hi - lo == 1:
            return 1
        i = lo + 1
        if self.lt(a[i], a[lo]):
            i += 1
            while i < hi and self.lt(a[i], a[i - 1]):
                i += 1
            a[lo:i] = a[lo:i][::-1]
        else:
            i += 1
            while i < hi and not self.lt(a[i], a[i - 1]):
                i += 1
        return i - lo

    def binsort(self, lo, hi, start):
        """Binary insertion sort of a[lo:hi], given a[lo:start] sorted."""
        a = self.a
        for i in range(max(start, lo + 1), hi):
            pivot = a[i]
            left, right = lo, i
            while left < right:              # rightmost slot: keeps ties stable
                mid = (left + right) // 2
                if self.lt(pivot, a[mid]):
                    right = mid
                else:
                    left = mid + 1
            a[left + 1:i + 1] = a[left:i]
            a[left] = pivot

    def merge_at(self, i):
        """Merge stack[i] with stack[i+1]; they are adjacent by construction."""
        (s1, l1), (s2, l2) = self.stack[i], self.stack[i + 1]
        self.merges.append((l1, l2))
        a = self.a
        left = a[s1:s1 + l1]                 # copy the left side out
        out, j, k, end = s1, 0, s2, s2 + l2
        while j < l1 and k < end:
            if self.lt(a[k], left[j]):       # strict: equal keeps the left one
                a[out] = a[k]
                k += 1
            else:
                a[out] = left[j]
                j += 1
            out += 1
        while j < l1:
            a[out] = left[j]
            j += 1
            out += 1
        self.stack[i:i + 2] = [(s1, l1 + l2)]

    def collapse(self):
        st = self.stack
        while len(st) > 1:
            n = len(st) - 2
            if n > 0 and st[n - 1][1] <= st[n][1] + st[n + 1][1]:
                if st[n - 1][1] < st[n + 1][1]:
                    n -= 1
                self.merge_at(n)
            elif st[n][1] <= st[n + 1][1]:
                self.merge_at(n)
            else:
                break

    def sort(self):
        a = self.a
        n = len(a)
        if n < 2:
            return a
        minrun = compute_minrun(n)
        lo = 0
        while lo < n:
            run = self.count_run(lo, n)
            if run < minrun:
                force = min(minrun, n - lo)
                self.binsort(lo, lo + force, lo + run)
                run = force
            self.stack.append((lo, run))
            self.collapse()
            self.max_depth = max(self.max_depth, len(self.stack))
            if not invariant_holds([r[1] for r in self.stack]):
                self.invariant_breaks += 1
            lo += run
        while len(self.stack) > 1:
            self.merge_at(len(self.stack) - 2)
        return a


def invariant_holds(lens):
    """The two invariants, over the whole stack rather than just its top."""
    for i in range(len(lens) - 1):
        if lens[i] <= lens[i + 1]:
            return False
    for i in range(len(lens) - 2):
        if lens[i] <= lens[i + 1] + lens[i + 2]:
            return False
    return True


def replay(lengths):
    """Run merge_collapse on run lengths alone, no data.

    Returns the first stack reached whose *global* invariant is broken, or
    None. merge_collapse only ever inspects the top three entries, which is
    what makes this question interesting.
    """
    st = []
    for L in lengths:
        st.append(L)
        while len(st) > 1:
            n = len(st) - 2
            if n > 0 and st[n - 1] <= st[n] + st[n + 1]:
                if st[n - 1] < st[n + 1]:
                    n -= 1
                st[n:n + 2] = [st[n] + st[n + 1]]
            elif st[n] <= st[n + 1]:
                st[n:n + 2] = [st[n] + st[n + 1]]
            else:
                break
        if not invariant_holds(st):
            return list(st)
    return None


def mergesort_cmps(a):
    """Plain top-down merge sort, counting comparisons only."""
    cnt = 0

    def ms(x):
        nonlocal cnt
        if len(x) < 2:
            return x
        mid = len(x) // 2
        l, r = ms(x[:mid]), ms(x[mid:])
        out, i, j = [], 0, 0
        while i < len(l) and j < len(r):
            cnt += 1
            if r[j] < l[i]:
                out.append(r[j]); j += 1
            else:
                out.append(l[i]); i += 1
        out += l[i:] + r[j:]
        return out

    ms(a)
    return cnt


class Rec:
    """Compares on k only, so i reveals whether the sort was stable."""
    __slots__ = ("k", "i")

    def __init__(self, k, i):
        self.k, self.i = k, i

    def __lt__(self, other):
        return self.k < other.k


def datasets(n, rng):
    sorted_ = list(range(n))
    nearly = sorted_[:]
    for _ in range(n // 100):
        x, y = rng.randrange(n), rng.randrange(n)
        nearly[x], nearly[y] = nearly[y], nearly[x]
    chunks = []
    for _ in range(8):
        chunks += sorted(rng.randrange(n) for _ in range(n // 8))
    return [
        ("random", [rng.randrange(n) for _ in range(n)]),
        ("sorted", sorted_),
        ("reversed", sorted_[::-1]),
        ("sorted, 1% swapped", nearly),
        ("8 sorted chunks", chunks),
        ("few distinct (16)", [rng.randrange(16) for _ in range(n)]),
    ]


def main():
    rng = random.Random(20261205)

    for trial in range(400):
        n = rng.randrange(0, 300)
        a = [rng.randrange(max(1, n // 3)) for _ in range(n)]
        assert Sorter(a[:]).sort() == sorted(a), ("wrong", a)
    recs = [Rec(rng.randrange(20), i) for i in range(3000)]
    out = Sorter(recs[:]).sort()
    assert [(r.k, r.i) for r in out] == sorted((r.k, r.i) for r in recs)
    print("correct and stable: 400 random lists, plus 3000 records with ties\n")

    n = 20000
    import math
    bound = math.lgamma(n + 1) / math.log(2)
    print(f"comparisons, n = {n}  (log2(n!) = {bound:,.0f})")
    print(f"  {'input':20} {'timsort':>10} {'mergesort':>10} {'runs':>6} "
          f"{'merges':>7} {'depth':>6}")
    for name, data in datasets(n, rng):
        s = Sorter(data[:])
        s.sort()
        ms = mergesort_cmps(data[:])
        runs = len(s.merges) + 1
        print(f"  {name:20} {s.cmps:>10,} {ms:>10,} {runs:>6} "
              f"{len(s.merges):>7} {s.max_depth:>6}")
        assert s.invariant_breaks == 0, name

    print("\nstack invariant held after every push, on all six inputs")
    s = Sorter(datasets(n, rng)[3][1])
    s.sort()
    ratios = [max(a, b) / min(a, b) for a, b in s.merges]
    print(f"merge balance on 'sorted, 1% swapped': worst left:right "
          f"{max(ratios):.1f}, median {sorted(ratios)[len(ratios) // 2]:.1f}")

    print("\nmerge_collapse looks at three entries; the invariant covers all:")
    for lengths in ([120, 80, 25, 20, 30], [120, 80, 25, 20, 30, 1000]):
        broken = replay(lengths)
        print(f"  {str(lengths):32} -> "
              + (f"invariant broken at {broken}" if broken else "holds"))
    found, best = 0, None
    for _ in range(200000):
        k = rng.randrange(4, 7)
        seq = [rng.randrange(1, 200) for _ in range(k)]
        if replay(seq):
            found += 1
            if best is None or sum(seq) < sum(best):
                best = seq
    print(f"  {found:,} of 200,000 random run-length sequences break it; "
          f"smallest found {best}, total length {sum(best)}")


if __name__ == "__main__":
    main()

"""Eertree: every distinct palindromic substring of a string, built online.

The structure's two claims, both measured in main():

  1. Appending one character creates at most ONE new distinct palindrome.
     So a string of length n has at most n distinct palindromic substrings,
     and the tree never exceeds n + 2 nodes (the two roots included).
  2. The suffix-link tree gives every palindrome's occurrence count in one
     reverse pass, because a palindrome occurs wherever any palindrome
     linking to it occurs.

Node 0 is an imaginary root of length -1 (so single characters hang off it);
node 1 is the empty palindrome, length 0.
"""

import random


class Eertree:
    def __init__(self):
        self.s = []
        self.length = [-1, 0]      # imaginary root, empty palindrome
        self.link = [0, 0]
        self.next = [{}, {}]       # node -> char -> node for c + node + c
        self.parent = [-1, -1]     # how the node was built, for reconstruction
        self.char = ["", ""]
        self.occ = [0, 0]          # times this node was the longest suffix pal
        self.last = 1

    def _walk(self, start, i, c):
        """Nearest palindromic suffix v of s[:i] with s[i-len(v)-1] == c."""
        v = start
        while True:
            j = i - self.length[v] - 1
            if j >= 0 and self.s[j] == c:
                return v
            v = self.link[v]       # terminates: the len -1 root always matches

    def add(self, c):
        """Append c. Returns True iff a palindrome never seen before appeared."""
        self.s.append(c)
        i = len(self.s) - 1
        cur = self._walk(self.last, i, c)
        if c in self.next[cur]:
            self.last = self.next[cur][c]
            self.occ[self.last] += 1
            return False
        now = len(self.length)
        self.length.append(self.length[cur] + 2)
        self.next.append({})
        self.parent.append(cur)
        self.char.append(c)
        self.occ.append(1)
        if self.length[now] == 1:
            self.link.append(1)   # "a" -> empty palindrome
        else:
            t = self._walk(self.link[cur], i, c)
            self.link.append(self.next[t][c])
        self.next[cur][c] = now
        self.last = now
        return True

    def palindrome(self, v):
        """Rebuild a node's string from the chain of characters that built it."""
        half = []
        while v > 1:
            half.append(self.char[v])
            v = self.parent[v]
        half = "".join(half)       # outermost character first
        if v == 1:
            return half + half[::-1]          # even length, empty centre
        return half + half[:-1][::-1]         # odd length, innermost is centre

    def counts(self):
        """{palindrome: occurrences}, via one pass down decreasing length."""
        occ = list(self.occ)
        for v in sorted(range(2, len(self.length)), key=lambda x: -self.length[x]):
            occ[self.link[v]] += occ[v]
        return {self.palindrome(v): occ[v] for v in range(2, len(self.length))}


def brute(s):
    out = {}
    for i in range(len(s)):
        for j in range(i + 1, len(s) + 1):
            t = s[i:j]
            if t == t[::-1]:
                out[t] = out.get(t, 0) + 1
    return out


def main():
    random.seed(7)
    worst_nodes = 0
    for alpha in (2, 3, 5):
        for _ in range(400):
            s = "".join(random.choice("abcde"[:alpha]) for _ in range(random.randint(0, 40)))
            t, new = Eertree(), 0
            for c in s:
                new += t.add(c)
            assert t.counts() == brute(s), s
            assert new == len(t.length) - 2 <= len(s), s
            worst_nodes = max(worst_nodes, len(t.length) - len(s))
    print("random strings: counts match brute force, <=1 new palindrome per char")
    print(f"worst node count seen: n + {worst_nodes} (bound is n + 2)")

    for s in ("aaaaaaaa", "abacaba", "mississippi"):
        t = Eertree()
        for c in s:
            t.add(c)
        c = t.counts()
        top = max(c.items(), key=lambda kv: (len(kv[0]), kv[1]))
        print(f"{s:<12} {len(c):>3} distinct palindromes, longest {top[0]!r}")

    s = "".join(random.choice("ab") for _ in range(200000))
    t = Eertree()
    for ch in s:
        t.add(ch)
    print(f"200k chars over 'ab': {len(t.length) - 2} distinct palindromes, "
          f"{len(t.length)} nodes")


if __name__ == "__main__":
    main()

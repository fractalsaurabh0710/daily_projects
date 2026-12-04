# Eertree (Palindromic Tree)

Every distinct palindromic substring of a string, built online one character at a
time, in a structure that is at most `n + 2` nodes.

```
python3 eertree.py
```

The file runs its own tests: 1200 random strings over 2, 3 and 5 letters are
checked against a brute-force enumeration of palindromic substrings — occurrence
counts included — then three worked strings and one 200,000-character run.

## What makes it work

Two roots, not one. Node 1 is the empty palindrome; node 0 is an imaginary
palindrome of length `-1`, which exists only so that single characters have
something to hang off — `c + (length -1) + c` is one character, not two. Without
it, odd and even palindromes need separate code.

The structure's real claim is that appending one character creates **at most one**
new distinct palindrome. The longest palindromic suffix is the only candidate: any
shorter new palindromic suffix would also be a substring ending earlier, so it has
been seen before. That bounds the whole thing — a string of length `n` has at most
`n` distinct palindromic substrings, and the run reports hitting exactly the
`n + 2` node bound.

Occurrence counts come free from the suffix-link tree. A palindrome occurs wherever
anything linking to it occurs, so one pass over the nodes in decreasing length order
pushes each count onto its link.

The bound is loose where the alphabet is small: 200,000 random bits contain only
2,741 distinct palindromes, not 200,000, because every palindrome long enough to be
interesting has to appear by luck.

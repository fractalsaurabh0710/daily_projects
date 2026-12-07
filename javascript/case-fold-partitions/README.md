# Case-fold partitions

`a.toLowerCase() === b.toLowerCase()` and `a.toUpperCase() === b.toUpperCase()` are
the two one-liners everyone writes for case-insensitive comparison. They are not two
spellings of the same function.

Each one induces an equivalence relation on Unicode — group the code points by their
image under the mapping — so the question of whether they agree is a question about
two partitions of the same set. This builds both over all 0x110000 code points and
reports every pair the two relations disagree about.

## Run

    node case-fold.js

No dependencies. Runs in ~0.3 s and ends with `assert` checks on the claims below.

## What it found

Of the 3,037 cased code points, the lower fold merges 1,495 pairs and the upper fold
1,537 — and **60 pairs are merged by one fold and kept apart by the other**: 9 by
lower only, 51 by upper only.

- **Lower-only.** The compatibility singletons. `U+212A KELVIN SIGN` lowercases to
  plain `k` but uppercases to itself, so a lowercase comparison says `K == K` and an
  uppercase one says they differ — likewise `U+212B ANGSTROM SIGN`, and `ß` against
  capital `U+1E9E`, which lowercase both to `ß` while uppercase gives `SS` and `ẞ`.
- **Upper-only, and five times as many.** `U+017F LATIN SMALL LETTER LONG S` is
  *already* lowercase, so the lower fold leaves it alone while the upper fold folds it
  onto `S` — same shape for dotless `ı` against `i`, and micro sign `µ` against Greek
  `μ`. The asymmetry is structural: a character that is already lowercase and odd gets
  no chance to be normalised by `toLowerCase`.

Two more things the measurements settle:

- Case mapping is not length-preserving, so it cannot be done in a fixed-width buffer:
  102 single code points grow when uppercased, up to 3 code points (`ΐ` → `Ϊ́`), and
  `İ` grows when *lowercased*. 125 code points fail `up.toLowerCase() === lo`.
- Each fold is idempotent — 0 code points fail it — so folding twice is safe. It is
  just not invertible, which is the whole source of the disagreement above.

Locale makes it a third function: `'I'.toLocaleLowerCase('tr')` is `ı`, not `i`, so a
Turkish locale and the default disagree on the most common letter pair in the table.

## Non-obvious bit

A caseless code point can still be the *target* of a mapping, which puts it in a class
with a cased one. The scan skips caseless code points (they are singletons in both
partitions), so they have to be folded back in afterwards by looking at the class keys
— without that step `ı`/`I` and `ſ`/`s` never show up, since `ı` and `ſ` are the cased
members and the plain ASCII letters would be missing from their own buckets.

# Loose Equality

`IsLooselyEqual` (ECMA-262 7.2.14) written out from the spec, then checked
against the engine's own `==` on every ordered pair of a 31-value corpus — all
961 agree, exceptions included.

## Run

    node main.js

Exits non-zero if the reimplementation and the engine ever disagree.

## The interesting part

The algorithm is fourteen numbered steps and almost every surprising `==`
result is a consequence of *where* a step sits rather than of what it does.
Booleans are numified at step 10; objects are not primitivised until step 12.
So `[] == false` does not ask whether `[]` is falsy — it becomes `[] == 0`,
then `"" == 0`, then `0 == 0`. Writing the steps in the wrong order gives a
function that still passes most of the corpus and fails exactly the famous
cases.

Three measurements of how far `==` is from being an equivalence relation:

- **reflexivity** fails for one value, `NaN`
- **symmetry** holds everywhere, which is not obvious, because the spec text
  is asymmetric — steps 5/6, 7/8, 9/10 and 11/12 exist only to re-enter the
  algorithm with the arguments swapped
- **transitivity** fails on 396 of the ordered triples, because the relation
  routes through conversions that collapse different values onto the same
  number: `"" == false` and `false == "0"`, but `"" != "0"`

148 of the 961 pairs are `==` but not `===`.

`new Date(0) == 0` is false while `+new Date(0) == 0` is true: `Date` is the
one builtin whose `Symbol.toPrimitive` answers the `"default"` hint with
`"string"` rather than falling through to `valueOf`, so step 12 hands step 6
a date string.

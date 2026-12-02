# Corner the Lady

Wythoff's game, 1907. A queen sits on a 12x12 board and may move left, down, or
diagonally down-left, any distance. Whoever lands her on the corner wins. You move
first, and the game always starts you on a square from which a winning move exists.

Open `index.html` in a browser.

## The interesting part

The losing squares are not found by searching. They are
`(floor(k*phi), floor(k*phi) + k)` and its mirror, for `k = 1, 2, 3, ...` — the
Beatty pairs of the golden ratio. On this board that is `(1,2) (3,5) (4,7) (6,10)`,
their mirrors, and the corner: nine squares out of 144, and the formula gets every
one of them with no board, no recursion and no table.

The page does not take that on trust. It runs a full retrograde analysis first —
a square is cold if every move out of it lands hot, with the corner cold vacuously
because whoever has to move from there has already lost — and then compares the
result against the closed form square by square, which is the line printed under
the board. The purple squares are the cold ones, left visible so the strategy is
watchable: every move you make lands you on a hot square, and the reply hands the
cold one straight back.

Why the golden ratio at all: the cold squares must use each row and each column
exactly once and each *difference* `b - a` exactly once, and a pair of Beatty
sequences from an irrational `phi` with `phi^2 = phi + 1` is the only thing that
partitions the integers that way.

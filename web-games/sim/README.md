# Sim

The game of Sim, played on K6: six dots, all fifteen edges between them, and two
players claiming one edge per turn. Close a triangle in **your own** colour and
you lose. Red plays second, and plays well.

## Run it

Open `index.html` in a browser. To check the claims instead:

    node sim.js

## Why it cannot be drawn

Ramsey's theorem gives R(3,3) = 6: any 2-colouring of K6's edges contains a
monochromatic triangle. So the board cannot be filled peacefully — by move 15
somebody has closed a triangle, and the game has no draw to play for.

`node sim.js` checks this by brute force rather than citing it: all 32,768
colourings of K6 are enumerated and none avoids a monochromatic triangle, while
K5 has exactly 12 that do. Those 12 are all the same picture — a pentagon in one
colour against a pentagram in the other, which is forced, because the complement
of a 5-cycle in K5 is another 5-cycle. Six is the threshold, not just a bound.

## The interesting part

The theorem shows up in the engine as a *missing branch*. `winnable()` asks only
whether the player to move has a safe edge; if they have none, that is already
the loss, and the recursion returns without ever considering a third outcome. A
search written for a game that could be drawn needs that case. Here Ramsey's
result is what licenses leaving it out.

The engine starves its opponent of safe replies while the board is wide, and
switches to an exact search once ten edges remain — small enough to solve
outright with a memo on the colouring. Across 300 self-play games no game is
ever decided before move 11, and 80 of 300 run the full 15.

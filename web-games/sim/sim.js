'use strict';
// Sim: two players colour the edges of K6 in turn, and whoever completes a
// triangle in their OWN colour loses. Ramsey's R(3,3) = 6 says every
// 2-colouring of K6 holds a monochromatic triangle, so the game cannot be
// drawn: by move 15 somebody has lost. Run this file with node to check that
// exhaustively, and to watch the engine play itself.

function build(n) {
  const edges = [], index = new Map();
  for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) {
    index.set(a * n + b, edges.length);
    edges.push([a, b]);
  }
  const id = (a, b) => index.get(Math.min(a, b) * n + Math.max(a, b));
  const triangles = [];
  for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) for (let c = b + 1; c < n; c++)
    triangles.push([id(a, b), id(b, c), id(a, c)]);
  const trisAt = edges.map((_, e) => triangles.filter(t => t.includes(e)));
  return { n, edges, triangles, trisAt };
}

const K6 = build(6);
const EXACT_FROM = 10;              // search exactly once this few edges remain

const newState = (g = K6) => new Int8Array(g.edges.length).fill(-1);
const openMoves = state => [...state.keys()].filter(e => state[e] < 0);

// Playing e closes a triangle p already owns: an immediate loss.
function losing(g, state, e, p) {
  return g.trisAt[e].some(t => t.every(x => x === e || state[x] === p));
}
function safeMoves(g, state, p) {
  return openMoves(state).filter(e => !losing(g, state, e, p));
}

// Can the player to move force a win? Having no safe move IS the loss -- every
// edge left would close a triangle -- so there is no third outcome to test for.
function winnable(g, state, p, memo) {
  const key = state.join('') + p;
  const seen = memo.get(key);
  if (seen !== undefined) return seen;
  let win = false;
  for (const e of safeMoves(g, state, p)) {
    state[e] = p;
    const reply = winnable(g, state, 1 - p, memo);
    state[e] = -1;
    if (!reply) { win = true; break; }
  }
  memo.set(key, win);
  return win;
}

function shuffled(xs) {
  const a = xs.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function aiMove(g, state, p) {
  const safe = shuffled(safeMoves(g, state, p));
  if (!safe.length) return openMoves(state)[0] ?? null;   // forced to lose
  if (openMoves(state).length <= EXACT_FROM) {
    const memo = new Map();
    for (const e of safe) {
      state[e] = p;
      const reply = winnable(g, state, 1 - p, memo);
      state[e] = -1;
      if (!reply) return e;                               // proven win
    }
  }
  let best = safe[0], fewest = Infinity;                   // else: starve them
  for (const e of safe) {
    state[e] = p;
    const n = safeMoves(g, state, 1 - p).length;
    state[e] = -1;
    if (n < fewest) { fewest = n; best = e; }
  }
  return best;
}

const SIM = { build, K6, newState, openMoves, losing, safeMoves, winnable, aiMove, shuffled };

// --- checks: node sim.js ---------------------------------------------------

function drawFree(g) {                 // 2-colourings with no mono triangle
  let count = 0; const witnesses = [];
  for (let mask = 0; mask < (1 << g.edges.length); mask++) {
    const ok = !g.triangles.some(([x, y, z]) =>
      ((mask >> x) & 1) === ((mask >> y) & 1) && ((mask >> y) & 1) === ((mask >> z) & 1));
    if (ok) { count++; witnesses.push(mask); }
  }
  return { count, witnesses };
}

function selfPlay(g) {
  const state = newState(g);
  for (let p = 0, moves = 0; ; p = 1 - p) {
    const hadSafe = safeMoves(g, state, p).length > 0;
    const e = aiMove(g, state, p);
    if (e === null) throw new Error('no move on an unfinished board');
    const lost = losing(g, state, e, p);
    if (lost && hadSafe) throw new Error('engine walked into a triangle it could avoid');
    state[e] = p; moves++;
    if (lost) return { loser: p, moves };
  }
}

function ok(cond, msg) { if (!cond) throw new Error('FAIL ' + msg); console.log('ok  ' + msg); }

function runTests() {
  const k6 = drawFree(K6);
  ok(k6.count === 0, `K6: 0 of ${1 << 15} colourings avoid a monochromatic triangle -> no draws`);

  const K5 = build(5), k5 = drawFree(K5);
  ok(k5.count === 12, `K5: 12 of ${1 << 10} colourings do avoid one -- 6 is the threshold, not 5`);
  const bicyclic = k5.witnesses.every(mask => {
    const deg = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]];
    K5.edges.forEach(([a, b], e) => { const c = (mask >> e) & 1; deg[c][a]++; deg[c][b]++; });
    return deg.flat().every(d => d === 2);
  });
  ok(bicyclic, 'each of the 12 is two 5-cycles: pentagon against pentagram, nothing else');

  const games = 300, lengths = {};
  for (let i = 0; i < games; i++) {
    const { moves } = selfPlay(K6);
    if (moves > K6.edges.length) throw new Error('game ran past 15 moves');
    lengths[moves] = (lengths[moves] || 0) + 1;
  }
  ok(true, `${games} self-play games, every one decided; move counts ${JSON.stringify(lengths)}`);
}

if (typeof module !== 'undefined') {
  module.exports = SIM;
  if (require.main === module) runTests();
} else if (typeof window !== 'undefined') {
  window.SIM = SIM;
}

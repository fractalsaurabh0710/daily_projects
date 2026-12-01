// Loose equality (==) reimplemented from the spec, then checked against the engine.
//
// IsLooselyEqual, ECMA-262 7.2.14. The point of writing it out is that the step
// ORDER is the whole algorithm: booleans are numified before objects are
// primitivised, which is why `[] == false` is true.

const typeOf = (v) =>
  v === null ? 'null'
  : typeof v === 'object' || typeof v === 'function' ? 'object'
  : typeof v; // undefined | boolean | number | string | bigint | symbol

function toPrimitive(o, hint = 'default') {
  const exotic = o[Symbol.toPrimitive];
  if (exotic !== undefined && exotic !== null) {
    const r = exotic.call(o, hint);
    if (typeOf(r) !== 'object') return r;
    throw new TypeError('Cannot convert object to primitive value');
  }
  // OrdinaryToPrimitive: hint "default" behaves as "number" -> valueOf first.
  for (const m of hint === 'string' ? ['toString', 'valueOf'] : ['valueOf', 'toString']) {
    const f = o[m];
    if (typeof f === 'function') {
      const r = f.call(o);
      if (typeOf(r) !== 'object') return r;
    }
  }
  throw new TypeError('Cannot convert object to primitive value');
}

function stringToBigInt(s) {
  try { return BigInt(s); } catch { return undefined; } // SyntaxError -> undefined
}

// 7.2.15 IsStrictlyEqual, i.e. ===
function strictEq(x, y) {
  if (typeOf(x) !== typeOf(y)) return false;
  if (typeOf(x) === 'number') {
    if (Number.isNaN(x) || Number.isNaN(y)) return false;
    return x === y; // +0 === -0
  }
  if (typeOf(x) === 'bigint') return x === y;
  return x === y;
}

function looseEq(x, y) {
  const tx = typeOf(x), ty = typeOf(y);
  if (tx === ty) return strictEq(x, y);                              // 1
  if (tx === 'null' && ty === 'undefined') return true;              // 2
  if (tx === 'undefined' && ty === 'null') return true;              // 3
  if (tx === 'number' && ty === 'string') return looseEq(x, Number(y));   // 5
  if (tx === 'string' && ty === 'number') return looseEq(Number(x), y);   // 6
  if (tx === 'bigint' && ty === 'string') {                          // 7
    const n = stringToBigInt(y);
    return n === undefined ? false : looseEq(x, n);
  }
  if (tx === 'string' && ty === 'bigint') return looseEq(y, x);      // 8
  if (tx === 'boolean') return looseEq(x ? 1 : 0, y);                // 9
  if (ty === 'boolean') return looseEq(x, y ? 1 : 0);                // 10
  const prim = new Set(['number', 'bigint', 'string', 'symbol']);
  if (prim.has(tx) && ty === 'object') return looseEq(x, toPrimitive(y)); // 11
  if (tx === 'object' && prim.has(ty)) return looseEq(toPrimitive(x), y); // 12
  if ((tx === 'bigint' && ty === 'number') || (tx === 'number' && ty === 'bigint')) { // 13
    const [n, b] = tx === 'number' ? [x, y] : [y, x];
    if (!Number.isFinite(n)) return false;
    return Number.isInteger(n) && BigInt(n) === b;
  }
  return false;                                                      // 14
}

// ---------------------------------------------------------------- the corpus

const V = [
  ['undefined', undefined], ['null', null],
  ['true', true], ['false', false],
  ['0', 0], ['-0', -0], ['1', 1], ['NaN', NaN], ['Infinity', Infinity],
  ['""', ''], ['" "', ' '], ['"\\n"', '\n'], ['"0"', '0'], ['"1"', '1'],
  ['"false"', 'false'], ['"0x10"', '0x10'], ['16', 16],
  ['0n', 0n], ['1n', 1n],
  ['[]', []], ['[0]', [0]], ['[1]', [1]], ['[[]]', [[]]], ['["0"]', ['0']],
  ['{}', {}],
  ['new Number(0)', new Number(0)], ['new String("")', new String('')],
  ['new Boolean(false)', new Boolean(false)],
  ['new Date(0)', new Date(0)],
  ['Symbol.iterator', Symbol.iterator],
  ['() => {}', () => {}],
];

const run = (f) => { try { return { ok: f() }; } catch (e) { return { err: e.constructor.name }; } };

// 1. Does the reimplementation match the engine on every ordered pair?
let pairs = 0, mismatches = [], disagree = [];
for (const [an, a] of V) for (const [bn, b] of V) {
  pairs++;
  const mine = run(() => looseEq(a, b));
  const real = run(() => a == b); // eslint-disable-line eqeqeq
  if (JSON.stringify(mine) !== JSON.stringify(real)) mismatches.push([an, bn, mine, real]);
  if (real.ok === true && (a === b) === false) disagree.push([an, bn]);
}

console.log(`corpus: ${V.length} values, ${pairs} ordered pairs`);
console.log(`spec reimplementation vs engine ==  : ${mismatches.length ? 'MISMATCH' : 'identical on all ' + pairs}`);
for (const [an, bn, mine, real] of mismatches.slice(0, 10)) {
  console.log(`   ${an} == ${bn}  mine=${JSON.stringify(mine)} engine=${JSON.stringify(real)}`);
}
console.log(`pairs where == is true but === is false: ${disagree.length}`);

// 2. == is not an equivalence relation. Reflexivity first.
const irreflexive = V.filter(([, v]) => !looseEq(v, v)).map(([n]) => n);
console.log(`\nreflexivity  x == x fails for: ${irreflexive.join(', ') || 'nothing'}`);

// Symmetry: the algorithm is written asymmetrically, so check it.
const asym = [];
for (const [an, a] of V) for (const [bn, b] of V) {
  if (run(() => looseEq(a, b)).ok !== run(() => looseEq(b, a)).ok) asym.push([an, bn]);
}
console.log(`symmetry     x == y  !=  y == x for: ${asym.length} pairs`);

// Transitivity: a == b and b == c but a != c.
const names = V.map(([n]) => n);
const eq = V.map(([, a]) => V.map(([, b]) => run(() => looseEq(a, b)).ok === true));
const broken = [];
for (let i = 0; i < V.length; i++)
  for (let j = 0; j < V.length; j++)
    for (let k = 0; k < V.length; k++)
      if (i !== j && j !== k && i !== k && eq[i][j] && eq[j][k] && !eq[i][k])
        broken.push([names[i], names[j], names[k]]);

console.log(`transitivity a==b, b==c, a!=c holds for: ${broken.length} ordered triples`);
for (const [a, b, c] of broken.slice(0, 6)) {
  console.log(`   ${a} == ${b} == ${c},  but ${a} != ${c}`);
}

// 3. The step-order claims, each one a consequence of where its step sits.
const order = [
  ['[] == false', () => [] == false, true, 'step 10 numifies the boolean before step 12 ever primitivises []'],
  ['[] == ![]', () => [] == ![], true, 'same thing wearing a disguise'],
  ['"0x10" == 16', () => '0x10' == 16, true, 'ToNumber(string) takes hex, so this is 16 == 16'],
  ['"0x10" == 16n', () => '0x10' == 16n, true, 'StringToBigInt takes hex too'],
  ['" " == 0', () => ' ' == 0, true, 'ToNumber trims to "" which is 0, not NaN'],
  ['" " == 0n', () => ' ' == 0n, true, 'StringToBigInt(" ") is 0n as well'],
  ['new Boolean(false) == false', () => new Boolean(false) == false, true, 'not step 1: a wrapper is an object'],
  ['new Boolean(false) == true', () => new Boolean(false) == true, false, 'and it is not truthy-tested either'],
  ['new Date(0) == 0', () => new Date(0) == 0, false, 'Date hints "string" from Symbol.toPrimitive, so this is "Thu Jan 01..." == 0'],
  ['+new Date(0) == 0', () => +new Date(0) == 0, true, 'unary + hints "number" instead'],
  ['1n == 1', () => 1n == 1, true, 'step 13 compares mathematical values, no conversion'],
  ['1n == 1.5', () => 1n == 1.5, false, 'and a non-integer has no mathematical equal'],
];
console.log('\nstep order:');
let bad = 0;
for (const [src, f, want, why] of order) {
  const got = f();
  if (got !== want) { bad++; console.log(`   FAIL ${src} -> ${got}, expected ${want}`); }
  else console.log(`   ${String(got).padEnd(5)} ${src.padEnd(28)} ${why}`);
}

const fail = mismatches.length + bad;
console.log(`\n${fail === 0 ? 'all checks passed' : fail + ' CHECKS FAILED'}`);
process.exit(fail === 0 ? 0 : 1);

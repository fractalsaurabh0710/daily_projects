#!/usr/bin/env node
'use strict';

// `a.toLowerCase() === b.toLowerCase()` and `a.toUpperCase() === b.toUpperCase()`
// are the two one-liners everyone reaches for when comparing strings
// case-insensitively. They are not two spellings of the same function.
//
// Each one induces an equivalence relation on Unicode: group the code points by
// their image under the mapping. This script builds both partitions over every
// code point and reports exactly where they disagree.

const MAX = 0x10ffff;

const hex = (cp) => 'U+' + cp.toString(16).toUpperCase().padStart(4, '0');
const lit = (s) => JSON.stringify(s);
const cps = (s) => [...s].length;

function push(map, key, cp) {
  const bucket = map.get(key);
  if (bucket) bucket.push(cp);
  else map.set(key, [cp]);
}

// ----------------------------------------------------------------- the scan

const lowerClass = new Map(); // toLowerCase() result -> code points mapping to it
const upperClass = new Map(); // toUpperCase() result -> code points mapping to it
const grows = [];             // uppercasing adds code points
const shrinksUp = [];         // lowercasing adds code points
const notIdempotent = [];     // fold(fold(c)) !== fold(c)
const asymmetric = [];        // up.toLowerCase() !== lo
let cased = 0;

for (let cp = 0; cp <= MAX; cp++) {
  if (cp >= 0xd800 && cp <= 0xdfff) continue; // lone surrogates
  const c = String.fromCodePoint(cp);
  const lo = c.toLowerCase();
  const up = c.toUpperCase();
  if (lo === c && up === c) continue; // caseless: a singleton in both partitions
  cased++;

  push(lowerClass, lo, cp);
  push(upperClass, up, cp);

  if (cps(up) > 1) grows.push(cp);
  if (cps(lo) > 1) shrinksUp.push(cp);
  if (lo.toLowerCase() !== lo || up.toUpperCase() !== up) notIdempotent.push(cp);
  if (up.toLowerCase() !== lo) asymmetric.push(cp);
}

// A caseless code point can still be the *target* of a mapping (so it shares a
// class with a cased one). The loop above skipped it, so fold it back in here --
// the keys are few, and missing this loses real collisions.
for (const [map, fold] of [[lowerClass, 'toLowerCase'], [upperClass, 'toUpperCase']]) {
  for (const [key, members] of map) {
    if (cps(key) !== 1) continue;
    const t = key.codePointAt(0);
    if (!members.includes(t) && key[fold]() === key && key.toLowerCase() === key.toUpperCase()) {
      members.push(t);
    }
  }
}

// --------------------------------------------------------- compare partitions

function pairsOf(classes) {
  const pairs = new Set();
  for (const members of classes.values()) {
    if (members.length < 2) continue;
    const s = [...members].sort((a, b) => a - b);
    for (let i = 0; i < s.length; i++)
      for (let j = i + 1; j < s.length; j++) pairs.add(s[i] + ':' + s[j]);
  }
  return pairs;
}

const loPairs = pairsOf(lowerClass);
const upPairs = pairsOf(upperClass);
const loOnly = [...loPairs].filter((p) => !upPairs.has(p));
const upOnly = [...upPairs].filter((p) => !loPairs.has(p));

const describe = (p) => {
  const [a, b] = p.split(':').map(Number);
  const [x, y] = [String.fromCodePoint(a), String.fromCodePoint(b)];
  return `${hex(a)} ${lit(x)} / ${hex(b)} ${lit(y)}` +
    `  lower ${lit(x.toLowerCase())},${lit(y.toLowerCase())}` +
    `  upper ${lit(x.toUpperCase())},${lit(y.toUpperCase())}`;
};

// ------------------------------------------------------------------- report

console.log(`cased code points                 ${cased}`);
console.log(`lower-fold classes                ${lowerClass.size}  (collisions: ${[...lowerClass.values()].filter((m) => m.length > 1).length})`);
console.log(`upper-fold classes                ${upperClass.size}  (collisions: ${[...upperClass.values()].filter((m) => m.length > 1).length})`);
console.log(`pairs merged by lower fold        ${loPairs.size}`);
console.log(`pairs merged by upper fold        ${upPairs.size}`);
console.log(`  merged by lower, split by upper ${loOnly.length}`);
console.log(`  merged by upper, split by lower ${upOnly.length}`);
console.log(`uppercasing adds code points      ${grows.length}  (max ${Math.max(...grows.map((c) => cps(String.fromCodePoint(c).toUpperCase())))} from 1)`);
console.log(`lowercasing adds code points      ${shrinksUp.length}`);
console.log(`up-then-down !== down             ${asymmetric.length}`);
console.log(`fold not idempotent               ${notIdempotent.length}`);

const sample = (label, list) => {
  console.log(`\n${label}`);
  if (!list.length) return console.log('  (none)');
  for (const p of list.slice(0, 6)) console.log('  ' + describe(p));
  if (list.length > 6) console.log(`  ... and ${list.length - 6} more`);
};

sample('equal under toLowerCase, different under toUpperCase:', loOnly);
sample('equal under toUpperCase, different under toLowerCase:', upOnly);

console.log('\nlongest uppercase expansions:');
for (const cp of grows.sort((a, b) =>
  cps(String.fromCodePoint(b).toUpperCase()) - cps(String.fromCodePoint(a).toUpperCase())).slice(0, 4))
  console.log(`  ${hex(cp)} ${lit(String.fromCodePoint(cp))} -> ${lit(String.fromCodePoint(cp).toUpperCase())}`);

console.log('\nlocale makes it a third function:');
for (const s of ['I', 'i', 'İ', 'ı'])
  console.log(`  ${lit(s)}  default ${lit(s.toLowerCase())}  tr ${lit(s.toLocaleLowerCase('tr'))}  az ${lit(s.toLocaleLowerCase('az'))}`);

// -------------------------------------------------------------------- checks

const assert = require('node:assert').strict;

// The two folds disagree in both directions; neither relation refines the other.
assert.ok(loOnly.length > 0 && upOnly.length > 0);

// Long s folds up to S but is already lowercase: upper merges it with s, lower does not.
assert.equal('ſ'.toUpperCase(), 'S');
assert.equal('ſ'.toLowerCase(), 'ſ');
assert.ok(upOnly.includes(Math.min(0x73, 0x17f) + ':' + Math.max(0x73, 0x17f)));

// Case mapping is not length-preserving, so it cannot be done in place.
assert.equal('ß'.toUpperCase(), 'SS');
assert.equal(cps('İ'.toLowerCase()), 2);

// But each fold is idempotent, so folding twice is safe -- just not reversible.
assert.equal(notIdempotent.length, 0);
assert.notEqual('ß'.toUpperCase().toLowerCase(), 'ß');

// Locale-aware lowercasing is a different function again.
assert.equal('I'.toLocaleLowerCase('tr'), 'ı');
assert.notEqual('I'.toLocaleLowerCase('tr'), 'I'.toLowerCase());

console.log('\nall checks passed');

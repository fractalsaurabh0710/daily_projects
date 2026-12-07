#!/usr/bin/env python3
"""benford - test a stream of numbers against Benford's first-digit law.

Reads numbers out of stdin or the named files, counts leading significant
digits, and scores them with chi-square and Nigrini's MAD. It also reports the
spread of the data in decades, because the test is meaningless on data that
does not span orders of magnitude -- and prints a warning rather than a verdict
when it does not.

    benford.py data.csv
    cat ledger.txt | benford.py
    benford.py --selftest
"""

import math
import random
import re
import sys
from collections import Counter

# Numbers embedded anywhere in the text. A comma is read as a thousands
# separator, so "1,234.5" is one number and not two.
NUM = re.compile(r"[-+]?(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?")

# P(first digit = d) = log10(1 + 1/d): the mantissa is log-uniform, so digit d
# owns the interval [log10(d), log10(d+1)) of the log scale.
EXPECTED = [math.log10(1 + 1 / d) for d in range(1, 10)]

# Nigrini's first-digit MAD cutoffs (Benford's Law, 2012, table 5.1).
MAD_BANDS = ((0.006, "close conformity"), (0.012, "acceptable conformity"),
             (0.015, "marginal conformity"), (math.inf, "nonconformity"))


def digit_of_token(tok):
    """First significant digit of a numeric literal, read from its text.

    Exact, and deliberately never routed through float: the leading digit of a
    decimal literal is not always the leading digit of the double it parses to.
    `1e23` has no exact double -- the nearest one is 99999999999999991611392 --
    so a tool that reads digits off the float files it under 9, and every exact
    power of ten past 2**53 is misfiled the same way.
    """
    for ch in tok.lstrip("+-").replace(",", ""):
        if ch in "123456789":
            return int(ch)
        if ch in "0.":
            continue
        break  # reached the exponent with an all-zero mantissa
    return None


def first_digit(x):
    """Leading significant digit of a float, for values that were computed
    rather than written down.

    Read off the exponent form rather than with log10: floor(log10(x)) is one
    too low for values a hair under a power of ten, which would file
    0.9999999999999999 under digit 1.
    """
    if x == 0.0 or not math.isfinite(x):
        return None
    return int(f"{abs(x):.15e}"[0])


def extract(text):
    """Every number in the text, as (value, leading digit) pairs."""
    out = []
    for tok in NUM.findall(text):
        try:
            value = float(tok.replace(",", ""))
        except ValueError:
            continue
        out.append((value, digit_of_token(tok)))
    return out


def chi2_sf(x, dof):
    """Upper tail of the chi-square distribution.

    Only even dof is needed (the first-digit test has 8), and for even dof the
    series terminates, so this is exact rather than a numerical integration:
    P(X > x) = exp(-x/2) * sum_{i<dof/2} (x/2)^i / i!
    """
    if x <= 0:
        return 1.0
    term = math.exp(-x / 2)
    total = term
    for i in range(1, dof // 2):
        term *= (x / 2) / i
        total += term
    return min(total, 1.0)


def score(values, digits=None):
    """Digit counts, chi-square, MAD and decades of spread.

    `digits` is supplied when the leading digits came from the source literals;
    without it they are read off the floats.
    """
    if digits is None:
        digits = [first_digit(v) for v in values]
    digits = [d for d in digits if d]
    n = len(digits)
    if n == 0:
        return None
    counts = Counter(digits)
    obs = [counts.get(d, 0) for d in range(1, 10)]
    chi2 = sum((o - n * e) ** 2 / (n * e) for o, e in zip(obs, EXPECTED))
    mad = sum(abs(o / n - e) for o, e in zip(obs, EXPECTED)) / 9
    mags = [abs(v) for v in values if v != 0 and math.isfinite(v)]
    decades = math.log10(max(mags) / min(mags))
    return {"n": n, "obs": obs, "chi2": chi2, "p": chi2_sf(chi2, 8),
            "mad": mad, "decades": decades}


def verdict(mad):
    return next(name for limit, name in MAD_BANDS if mad < limit)


def report(s):
    """Print the table and the two statistics."""
    n = s["n"]
    print(f"n = {n} numbers, {s['decades']:.1f} decades of spread\n")
    print("  d   observed    expected")
    for d, (o, e) in enumerate(zip(s["obs"], EXPECTED), start=1):
        bar = "#" * round(o / n * 120)
        print(f"  {d}   {o / n:7.2%}    {e:7.2%}  {bar}")
    print(f"\nchi2 = {s['chi2']:8.2f} on 8 dof   p = {s['p']:.4f}"
          f"   (critical 15.51 at 5%)")
    print(f"MAD  = {s['mad']:8.4f}                  {verdict(s['mad'])}")
    if s["decades"] < 2:
        print("\nwarning: under 2 decades of spread -- the law does not apply "
              "here, so\n         a failed test says nothing about the data.")


def selftest():
    """Spread is necessary for conformity, and nowhere near sufficient."""
    random.seed(7)
    n = 40000
    head = f"{'sample':<26}{'decades':>8}{'chi2':>11}{'MAD':>9}  verdict"
    print("Lognormal samples: conformity arrives as the log spreads out.\n")
    print(head)
    for sigma in (0.2, 0.5, 1.0, 2.0, 4.0):
        s = score([math.exp(random.gauss(0, sigma)) for _ in range(n)])
        print(f"{'lognormal sigma=' + str(sigma):<26}{s['decades']:8.1f}"
              f"{s['chi2']:11.1f}{s['mad']:9.4f}  {verdict(s['mad'])}")

    print("\nUniform samples: legitimate data, plenty of spread, flat digits.\n")
    print(head)
    for lo, hi in ((1, 10), (1, 1000), (1, 10 ** 6)):
        s = score([random.uniform(lo, hi) for _ in range(n)])
        print(f"{f'uniform({lo}, {hi})':<26}{s['decades']:8.1f}"
              f"{s['chi2']:11.1f}{s['mad']:9.4f}  {verdict(s['mad'])}")

    # Uniform on [1, 10^k) is flat at 1/9 per digit however wide k is: each
    # decade is internally uniform, so it contributes a flat 1/9 of its own,
    # and a weighted average of flat distributions is flat.
    s = score([random.uniform(1, 10 ** 6) for _ in range(n)])
    assert all(abs(o / s["n"] - 1 / 9) < 0.01 for o in s["obs"]), s["obs"]
    assert s["decades"] > 4 and s["mad"] > 0.015

    # Known exact values, so the plumbing is checked and not just exercised.
    assert first_digit(0.9999999999999999) == 9, "mantissa read, not log10"
    assert first_digit(0.0) is None and first_digit(float("inf")) is None
    # The literal and the double it parses to disagree, and the literal wins.
    assert digit_of_token("1e23") == 1 and first_digit(1e23) == 9
    assert [digit_of_token(t) for t in ("-0.00042", "9.99", "007", "0.0")] \
        == [4, 9, 7, None]
    assert extract("qty 1,234.50 at -3.2e-4, id 007") == \
        [(1234.5, 1), (-3.2e-4, 3), (7.0, 7)]
    assert abs(chi2_sf(15.507, 8) - 0.05) < 1e-4, chi2_sf(15.507, 8)
    assert abs(chi2_sf(0.0, 8) - 1.0) < 1e-12
    # Benford's own digits must score zero against themselves.
    perfect = score([10 ** (i / 90000) for i in range(90000)])
    assert perfect["chi2"] < 0.01 and perfect["mad"] < 1e-5, perfect["chi2"]
    print("\nall assertions passed")


def main(argv):
    if "--selftest" in argv:
        return selftest()
    text = "".join(open(p, encoding="utf-8", errors="replace").read()
                   for p in argv) if argv else sys.stdin.read()
    pairs = extract(text)
    s = score([v for v, _ in pairs], [d for _, d in pairs])
    if s is None:
        sys.exit("benford: no usable numbers found")
    report(s)


if __name__ == "__main__":
    main(sys.argv[1:])

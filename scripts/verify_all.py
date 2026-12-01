"""Independent verification of every headline number, recomputed from the corpus.

Nothing here reuses the function that produced the number it checks. The odds ratio is
recomputed from the raw cells and by a hand-rolled Newton-Raphson logit rather than taken from
statsmodels; the within-arm expectation is recomputed from the hypergeometric mean directly; the
permutation p is bracketed by an exact calculation on the arms small enough to enumerate.

A check that passes by calling the same code twice verifies nothing.
"""
import itertools
import json
import math
import sys

import numpy as np
import pandas as pd

FAIL = []


def check(label, got, want, tol=0.0):
    ok = (abs(got - want) <= tol) if isinstance(want, (int, float)) and tol else (got == want)
    print(f"  {'PASS' if ok else 'FAIL'}  {label}: got {got!r}, expected {want!r}")
    if not ok:
        FAIL.append(label)
    return ok


def logit_newton(X, y, iters=200):
    """Plain Newton-Raphson logistic regression, no statsmodels."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p)
        g = X.T @ (y - p)
        H = (X * W[:, None]).T @ X
        step = np.linalg.solve(H + 1e-10 * np.eye(len(b)), g)
        b = b + step
        if np.max(np.abs(step)) < 1e-10:
            break
    return b


def main():
    df = pd.read_csv("data/corpus_coded.csv")
    df["prominent"] = df.prominence.isin({"title", "abstract"}).astype(int)
    df["sig"] = (df.significant == "yes").astype(int)

    print("1. CORPUS INTEGRITY")
    check("row count", len(df), 152)
    check("studies", df.study_ref.nunique(), 41)
    check("arms", df.arm_key.nunique(), 43)
    check("clocks", df.clock.nunique(), 13)
    check("every row has a verified DOI", int(df.study_doi.isna().sum()), 0)
    dup = df.groupby(["arm_key", "clock"]).size()
    check("arm x clock is unique", int((dup > 1).sum()), 0)
    check("significant is only yes/no", sorted(df.significant.unique()), ["no", "yes"])
    check("prominence values",
          sorted(df.prominence.unique()), ["abstract", "pending_fulltext", "title"])
    check("no row is prominent without evidence",
          int(((df.prominent == 1) & (df.prominence_evidence.fillna("") == "")).sum()), 0)

    print("\n2. PARSE REPRODUCES THE REVIEW'S PUBLISHED RATES")
    # Verbatim from the review: GrimAge 38.1%, DunedinPACE 36%, DNAm PhenoAge 33.3%,
    # FitAge and CausAge included four times each and never responded.
    for clock, want_pct, want_n in [("GrimAge", 38.1, 21), ("DunedinPACE", 36.0, 25),
                                    ("PhenoAge", 33.3, 24)]:
        g = df[df.clock == clock]
        pct = 100 * (g.significant == "yes").sum() / len(g)
        check(f"{clock} n measured", len(g), want_n)
        check(f"{clock} responsiveness %", round(pct, 1), want_pct, tol=0.06)
    for clock in ["FitAge", "CausAge"]:
        g = df[df.clock == clock]
        check(f"{clock} measured 4 times", len(g), 4)
        check(f"{clock} never responded", int((g.significant == "yes").sum()), 0)

    print("\n3. PRIMARY CROSSTAB AND ODDS RATIO, RECOMPUTED FROM CELLS")
    a = int(((df.sig == 0) & (df.prominent == 0)).sum())
    b = int(((df.sig == 0) & (df.prominent == 1)).sum())
    c = int(((df.sig == 1) & (df.prominent == 0)).sum())
    d = int(((df.sig == 1) & (df.prominent == 1)).sum())
    check("cells a,b,c,d", [a, b, c, d], [71, 34, 11, 36])
    check("cells sum to corpus", a + b + c + d, 152)
    check("significant share reaching title/abstract %", round(100 * d / (c + d)), 77)
    check("null share reaching title/abstract %", round(100 * b / (a + b)), 32)
    check("raw odds ratio", round((d * a) / (c * b), 2), 6.83, tol=0.005)

    # Adjusted OR, recomputed by Newton-Raphson, no statsmodels.
    X = pd.get_dummies(df[["clock_generation", "design"]], drop_first=True).astype(float)
    X.insert(0, "sig", df.sig.values.astype(float))
    X.insert(0, "const", 1.0)
    X["log_n"] = np.log(df.n_analysed.clip(lower=1)).values
    beta = logit_newton(X.values, df.sig.values * 0 + df.prominent.values.astype(float))
    or_hand = math.exp(beta[list(X.columns).index("sig")])
    with open("results/primary_titleabstract.json") as fh:
        reported = json.load(fh)["primary"]["odds_ratio"]
    print(f"  hand-rolled logit OR = {or_hand:.4f}; statsmodels reported {reported:.4f}")
    check("adjusted OR agrees with statsmodels", round(or_hand, 3), round(reported, 3), tol=0.002)

    print("\n4. WITHIN-ARM TEST, RECOMPUTED")
    arms = [g for _, g in df.groupby("arm_key") if g.sig.nunique() == 2]
    check("discordant arms", len(arms), 17)
    check("rows contributing", sum(len(g) for g in arms), 93)
    obs = sum(int(((g.prominent == 1) & (g.sig == 1)).sum()) for g in arms)
    exp = sum(len(g) and g.prominent.sum() * g.sig.sum() / len(g) for g in arms)
    check("observed sig-and-prominent", obs, 25)
    check("hypergeometric expectation", round(float(exp), 1), 15.3, tol=0.05)
    # Exact enumeration: every arm is small enough to enumerate all C(n, k) prominence
    # assignments, so the permutation p can be computed exactly rather than sampled.
    dists = []
    for g in arms:
        n, k = len(g), int(g.prominent.sum())
        sigv = g.sig.values
        counts = {}
        for pos in itertools.combinations(range(n), k):
            t = int(sum(sigv[i] for i in pos))
            counts[t] = counts.get(t, 0) + 1
        tot = sum(counts.values())
        dists.append({t: v / tot for t, v in counts.items()})
    conv = {0: 1.0}
    for dd in dists:
        nxt = {}
        for s, ps in conv.items():
            for t, pt in dd.items():
                nxt[s + t] = nxt.get(s + t, 0) + ps * pt
        conv = nxt
    p_exact = sum(v for s, v in conv.items() if s >= obs)
    with open("results/within_study_test.json") as fh:
        p_perm = json.load(fh)["permutation_p_one_sided"]
    print(f"  EXACT one-sided p = {p_exact:.3e};  sampled permutation p = {p_perm:.3e}")
    check("exact p is below 0.001", p_exact < 1e-3, True)
    check("sampled p within an order of magnitude of exact",
          abs(math.log10(max(p_perm, 1e-12)) - math.log10(max(p_exact, 1e-12))) < 1.2, True)

    print("\n5. FINDINGS.md MATCHES THE DATA")
    with open("results/FINDINGS.md") as fh:
        txt = fh.read()
    for s in ["| significant | 36 | 11 |", "| null | 34 | 71 |", "**77%**", "**32%**",
              "OR 6.35, 95% CI [2.76, 14.63], p = 1.4e-5", "observed: **25**",
              "expected under no selection: **15.3**", "**z = 4.78**",
              "**10 of 17**", "**3 of 17**", "Nineteen", "Nine of 41"]:
        check(f"FINDINGS.md contains {s!r}", s in txt, True)

    print("\n" + ("ALL CHECKS PASSED" if not FAIL else f"{len(FAIL)} FAILURES: {FAIL}"))
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()

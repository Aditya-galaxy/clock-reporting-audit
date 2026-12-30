"""Re-run the within-arm test under three definitions of "prominent".

The pre-specified definition is "named in the title or abstract". Two alternatives test whether
the finding depends on that choice:

  B. Named in a sentence of the abstract that states a result, not a methods list. This is the
     stricter reading of emphasis and it is the one the result-sentence flag was built for,
     before any effect was estimated.
  C. Named in the title only. The strictest possible reading.

Definition C is expected to be uninformative rather than reassuring: only four rows in this
corpus reach a title at all, so almost no arm is discordant on it and the conditional test has
nothing to condition on. Reported as undefined, which is what it is. A point estimate from two
or three strata would be noise dressed as a sensitivity analysis.

The Mantel-Haenszel estimate is bootstrapped over arms because its strata are sparse: several
contribute a zero cell, so the point estimate is unstable even where the test is not. Where
resampling cannot produce a finite estimate often enough, that is reported too.
"""
import argparse
import json
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "scripts")
from within_study_test import conditional_or, discordant, statistic

MIN_FINITE = 500  # below this the bootstrap interval is not reported


def run(df, prominent, n_boot, seed):
    d = df.copy()
    d["prominent"] = prominent.astype(int)
    sub = discordant(d)
    out = {"n_discordant_arms": int(sub.arm_key.nunique()) if len(sub) else 0,
           "n_rows": len(sub)}
    if sub.arm_key.nunique() < 5:
        out["status"] = ("undefined: fewer than five discordant arms, so there is nothing to "
                         "condition on")
        return out, sub
    obs, exp, var = statistic(sub)
    out.update({"observed": obs, "expected": exp,
                "z": float((obs - exp) / np.sqrt(var)) if var > 0 else None,
                "mantel_haenszel_or": float(conditional_or(sub))})
    arms = sorted(sub.arm_key.unique())
    rng = np.random.default_rng(seed)
    boot = []
    for _ in range(n_boot):
        pick = rng.choice(arms, size=len(arms), replace=True)
        s = pd.concat([sub[sub.arm_key == a].assign(arm_key=f"{a}#{i}")
                       for i, a in enumerate(pick)])
        boot.append(conditional_or(s))          # keep non-finite draws; they carry information
    boot = np.sort(np.asarray(boot, dtype=float))   # +inf sorts to the top
    n_fin = int(np.isfinite(boot).sum())
    out["n_finite_bootstrap"] = n_fin
    out["n_bootstrap"] = n_boot
    if n_fin >= MIN_FINITE:
        # Percentiles over the WHOLE distribution. Taking them over the finite subset instead
        # understates the upper limit: when more than 2.5% of resamples are infinite, the true
        # 97.5th percentile is itself infinite, however many finite draws remain.
        lo = boot[int(np.floor(0.025 * (n_boot - 1)))]
        hi = boot[int(np.ceil(0.975 * (n_boot - 1)))]
        out["bootstrap_ci"] = [float(lo), float(hi) if np.isfinite(hi) else None]
        out["bootstrap_ci_upper_unbounded"] = not np.isfinite(hi)
        if not np.isfinite(hi):
            out["status"] = (f"upper limit unbounded: {n_boot - n_fin} of {n_boot} resamples "
                             f"({100 * (n_boot - n_fin) / n_boot:.1f}%) gave an infinite odds "
                             "ratio, which is more than the 2.5% the upper tail allows")
    else:
        out["bootstrap_ci"] = None
        out["status"] = (f"interval withheld: only {n_fin} of {n_boot} resamples gave a "
                         "finite estimate")
    out.setdefault("status", "ok")
    return out, sub


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--boot", type=int, default=4000)
    ap.add_argument("--out", default="results/sensitivity_prominence_definitions.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus)
    df["sig"] = (df.significant == "yes").astype(int)
    ta = df.prominence.isin({"title", "abstract"})

    defs = [("A_pre_specified_title_or_abstract", ta, "named in title or abstract"),
            ("B_result_stating_sentence", ta & df.abstract_result_sentence.astype(bool),
             "named in a result-stating sentence of the abstract"),
            ("C_title_only", df.prominence.eq("title"), "named in the title only")]

    report = {}
    for key, mask, label in defs:
        res, _ = run(df, mask, args.boot, seed=20261201)
        res["definition"] = label
        res["n_rows_prominent_in_corpus"] = int(mask.sum())
        report[key] = res
        print(f"{key}")
        print(f"  {label}; {int(mask.sum())} of {len(df)} rows prominent")
        if res["status"].startswith("undefined"):
            print(f"  {res['status']}")
        else:
            if not res["bootstrap_ci"]:
                ci = "withheld"
            elif res["bootstrap_ci"][1] is None:
                ci = f"[{res['bootstrap_ci'][0]:.1f}, inf)"
            else:
                ci = f"[{res['bootstrap_ci'][0]:.1f}, {res['bootstrap_ci'][1]:.1f}]"

            print(f"  discordant arms {res['n_discordant_arms']}, rows {res['n_rows']}")
            print(f"  observed {res['observed']:.0f} vs expected {res['expected']:.1f}  "
                  f"(z = {res['z']:.2f})")
            print(f"  MH OR {res['mantel_haenszel_or']:.1f}  bootstrap 95% CI {ci}")
            if res["status"] != "ok":
                print(f"  note: {res['status']}")
        print()

    with open(args.out, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"written {args.out}")


if __name__ == "__main__":
    main()

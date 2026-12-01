"""The test that can kill the headline: is the selection within papers or between them?

The pre-specified model pools all rows and adjusts for covariates. It cannot separate two very
different worlds:

  A. Within-paper selection. A paper measures eight clocks, one moves, and that one goes in the
     abstract while the other seven do not. This is the audit's hypothesis.

  B. Between-paper differences. Papers that found nothing mention fewer clocks anywhere, and
     papers that found something mention more. No paper selects among its own clocks. The pooled
     odds ratio would still be large, and the hypothesis would still be wrong.

Eighteen of forty-one studies in this corpus had no clock move at all, so world B is a live
possibility rather than a technicality.

The discriminating analysis conditions on the arm. Only arms containing both a significant and a
null clock carry information; every between-paper difference is absorbed by the stratum and
cannot contribute. Implemented as a conditional (fixed-effects) logit via an exact permutation
test on the arm-stratified statistic, which needs no asymptotics and is valid at this corpus size.

If the within-arm effect vanishes, the headline is world B and the audit's claim does not hold.
"""
import argparse
import json

import numpy as np
import pandas as pd


def discordant(df):
    """Arms containing at least one significant and one null clock, and both prominence values."""
    keep = []
    for arm, g in df.groupby("arm_key"):
        if g.sig.nunique() == 2:
            keep.append(arm)
    return df[df.arm_key.isin(keep)].copy()


def statistic(df):
    """Sum over arms of (prominent & significant) minus its within-arm expectation.

    Within an arm, under the null that prominence is unrelated to significance, the number of
    significant-and-prominent rows follows a hypergeometric draw: choosing `n_prominent` rows out
    of `n_rows` without regard to which are significant.
    """
    obs = exp = var = 0.0
    for _, g in df.groupby("arm_key"):
        n, k, m = len(g), int(g.prominent.sum()), int(g.sig.sum())
        obs += float(((g.prominent == 1) & (g.sig == 1)).sum())
        exp += k * m / n
        if n > 1:
            var += k * m * (n - k) * (n - m) / (n * n * (n - 1))
    return obs, exp, var


def permute(df, n_iter, rng):
    """Shuffle prominence within each arm, preserving each arm's count of prominent rows."""
    obs, _, _ = statistic(df)
    groups = [g for _, g in df.groupby("arm_key")]
    count = 0
    for _ in range(n_iter):
        tot = 0.0
        for g in groups:
            p = rng.permutation(g.prominent.values)
            tot += float(((p == 1) & (g.sig.values == 1)).sum())
        if tot >= obs:
            count += 1
    return (count + 1) / (n_iter + 1)


def conditional_or(df):
    """Mantel-Haenszel odds ratio across arms: the within-arm pooled effect."""
    num = den = 0.0
    for _, g in df.groupby("arm_key"):
        n = len(g)
        a = float(((g.prominent == 1) & (g.sig == 1)).sum())
        b = float(((g.prominent == 1) & (g.sig == 0)).sum())
        c = float(((g.prominent == 0) & (g.sig == 1)).sum())
        d = float(((g.prominent == 0) & (g.sig == 0)).sum())
        num += a * d / n
        den += b * c / n
    return num / den if den else float("inf")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--iter", type=int, default=200000)
    ap.add_argument("--out", default="results/within_study_test.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus)
    df["prominent"] = df.prominence.isin({"title", "abstract"}).astype(int)
    df["sig"] = (df.significant == "yes").astype(int)

    sub = discordant(df)
    print(f"all rows: {len(df)} over {df.arm_key.nunique()} arms")
    print(f"arms with both a significant and a null clock: {sub.arm_key.nunique()}")
    print(f"rows contributing to the within-arm test: {len(sub)}\n")

    obs, exp, var = statistic(sub)
    rng = np.random.default_rng(20261201)
    p = permute(sub, args.iter, rng)
    mh = conditional_or(sub)
    z = (obs - exp) / np.sqrt(var) if var > 0 else float("nan")

    print("WITHIN-ARM TEST (between-paper differences cannot contribute)")
    print(f"  significant-and-prominent rows observed: {obs:.0f}")
    print(f"  expected if prominence ignored significance: {exp:.1f}")
    print(f"  Mantel-Haenszel odds ratio: {mh:.2f}")
    print(f"  z = {z:.2f}")
    print(f"  one-sided permutation p = {p:.5f}  ({args.iter} shuffles)")

    # The same quantity computed the other way: among discordant arms, how often is the
    # abstracted clock the significant one?
    rows = []
    for arm, g in sub.groupby("arm_key"):
        rows.append({"arm": arm, "n_clocks": len(g), "n_sig": int(g.sig.sum()),
                     "n_prominent": int(g.prominent.sum()),
                     "sig_and_prominent": int(((g.prominent == 1) & (g.sig == 1)).sum()),
                     "null_and_prominent": int(((g.prominent == 1) & (g.sig == 0)).sum())})
    per = pd.DataFrame(rows)
    print(f"\n  arms where every abstracted clock was a significant one: "
          f"{int((per.null_and_prominent == 0).sum())} of {len(per)}")
    print(f"  arms where every abstracted clock was a null one: "
          f"{int((per.sig_and_prominent == 0).sum())} of {len(per)}")

    with open(args.out, "w") as fh:

        json.dump({"n_arms_total": int(df.arm_key.nunique()),
               "n_arms_discordant": int(sub.arm_key.nunique()),
               "n_rows_contributing": len(sub),
               "observed": obs, "expected": exp, "z": None if np.isnan(z) else float(z),
               "mantel_haenszel_or": float(mh), "permutation_p_one_sided": float(p),
               "n_permutations": args.iter,
               "per_arm": rows}, fh, indent=2)
    print(f"\nwritten {args.out}")


if __name__ == "__main__":
    main()

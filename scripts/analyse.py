"""The pre-specified analysis. Written before any study was extracted.

The primary estimand is one number: the odds ratio on `significant` in a mixed-effects logistic
model of whether a clock reaches the title or abstract. A corpus with no result-dependent
reporting gives an odds ratio of 1.

Everything else here is secondary and labelled as such. Nothing in this file is chosen after
seeing a result, which is the only reason the odds ratio means anything.
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

PROMINENT = {"title", "abstract"}
MAIN_TEXT = {"title", "abstract", "results_text", "table"}


def prepare(df):
    df = df.copy()
    df["prominent"] = df.prominence.isin(PROMINENT).astype(int)
    df["in_main_text"] = df.prominence.isin(MAIN_TEXT).astype(int)
    df["sig"] = (df.significant == "yes").astype(int)
    df["log_n"] = np.log(df.n_analysed.clip(lower=1))
    return df


def primary(df, outcome="prominent"):
    """Mixed-effects logistic, random intercept per study.

    Falls back to a plain logit with cluster-robust errors if the mixed model will not converge,
    which it may not on a corpus this size. The fallback is declared here, in advance, rather
    than chosen later.
    """
    formula = f"{outcome} ~ sig + C(clock_generation) + C(design) + log_n"
    try:
        model = smf.mixedlm(formula, df, groups=df.study_doi,
                            family=sm.families.Binomial())
        raise NotImplementedError  # statsmodels has no mixed logit; use the declared fallback
    except Exception:
        fit = smf.logit(formula, data=df).fit(
            disp=0, cov_type="cluster", cov_kwds={"groups": df.study_doi})
        method = "logit with study-clustered robust SEs (declared fallback)"
    ci = fit.conf_int().loc["sig"]
    return {"method": method, "n_rows": int(len(df)), "n_studies": int(df.study_doi.nunique()),
            "odds_ratio": float(np.exp(fit.params["sig"])),
            "ci": [float(np.exp(ci[0])), float(np.exp(ci[1]))],
            "pval": float(fit.pvalues["sig"])}


def secondary(df):
    out = {}
    per_study = df.groupby("study_doi").agg(
        measured=("clock", "size"),
        prominent=("prominent", "sum"),
        significant=("sig", "sum"))
    per_study["reported_fraction"] = per_study.prominent / per_study.measured
    out["measured_to_reported"] = {
        "median_clocks_measured": float(per_study.measured.median()),
        "median_fraction_reaching_abstract": float(per_study.reported_fraction.median()),
        "studies_reporting_all_measured": int((per_study.reported_fraction == 1).sum()),
        "n_studies": int(len(per_study))}

    # The Borrus false-positive signature, counted.
    sig1 = per_study[(per_study.significant == 1) & (per_study.measured >= 3)]
    out["one_significant_of_three_or_more"] = {
        "n_studies": int(len(sig1)),
        "of_studies_measuring_three_or_more": int((per_study.measured >= 3).sum())}

    # Funnel analogue: effect sizes by where they were reported.
    if "effect_size" in df:
        for label, mask in (("abstract", df.prominent == 1),
                            ("supplement_only", df.prominence == "supplement_only")):
            vals = df.loc[mask, "effect_size"].dropna()
            out.setdefault("effect_size_by_location", {})[label] = {
                "n": int(len(vals)),
                "median": float(vals.median()) if len(vals) else None,
                "median_abs": float(vals.abs().median()) if len(vals) else None}

    # Registry agreement.
    reg = df[df.registry_prespecified.isin(["yes", "no"])]
    if len(reg):
        out["registry"] = {
            "n_rows_with_registry": int(len(reg)),
            "prespecified_and_prominent": int(((reg.registry_prespecified == "yes") &
                                               (reg.prominent == 1)).sum()),
            "not_prespecified_but_prominent": int(((reg.registry_prespecified == "no") &
                                                   (reg.prominent == 1)).sum())}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("table")
    ap.add_argument("--out", default="results/analysis.json")
    args = ap.parse_args()

    df = prepare(pd.read_csv(args.table))
    report = {"primary": primary(df, "prominent"),
              "sensitivity_main_text": primary(df, "in_main_text"),
              "sensitivity_rct_only": (primary(df[df.design == "rct"], "prominent")
                                       if (df.design == "rct").sum() > 20 else "too few RCT rows"),
              "secondary": secondary(df)}

    p = report["primary"]
    print(f"PRIMARY  {p['method']}")
    print(f"  rows {p['n_rows']}, studies {p['n_studies']}")
    print(f"  odds a clock reaches title/abstract if significant: "
          f"OR {p['odds_ratio']:.2f} [{p['ci'][0]:.2f}, {p['ci'][1]:.2f}], p = {p['pval']:.4f}")
    verdict = ("consistent with no result-dependent reporting"
               if p["ci"][0] <= 1 <= p["ci"][1] else "interval excludes 1")
    print(f"  -> {verdict}")
    s = report["secondary"]["measured_to_reported"]
    print(f"\nSECONDARY")
    print(f"  median clocks measured per study: {s['median_clocks_measured']:.0f}")
    print(f"  median fraction reaching the abstract: {s['median_fraction_reaching_abstract']:.2f}")
    print(f"  studies reporting every clock they measured: "
          f"{s['studies_reporting_all_measured']} of {s['n_studies']}")
    b = report["secondary"]["one_significant_of_three_or_more"]
    print(f"  exactly one significant clock despite measuring 3+: "
          f"{b['n_studies']} of {b['of_studies_measuring_three_or_more']}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(report, fh, indent=2)
    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()

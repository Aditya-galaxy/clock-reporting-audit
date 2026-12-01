"""Run the frozen primary analysis, and refuse the one sensitivity that is not yet computable.

`prominence == pending_fulltext` means the clock is named in neither the title nor the abstract.
For the primary binary that is a known negative, not missing data, so the primary test is
complete on all rows.

It is NOT a known negative for the main-text collapse. pending_fulltext conflates results text,
a table, a supplement and never being reported at all. Running that sensitivity now would score
every one of those as "not in main text", which is false for an unknown share of them. It is
withheld until the full papers are read. Refusing to compute it is not a deviation from the
pre-specification; computing it would be.
"""
import argparse
import json
import sys

import pandas as pd

sys.path.insert(0, "scripts")
import analyse


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--out", default="results/primary_titleabstract.json")
    args = ap.parse_args()

    df = analyse.prepare(pd.read_csv(args.corpus))
    ct = pd.crosstab(df.sig, df.prominent,
                     rownames=["significant"], colnames=["title/abstract"])
    print(f"rows {len(df)}, arms {df.arm_key.nunique()}, studies {df.study_doi.nunique()}\n")
    print(ct.to_string())
    a, b, c, d = ct.loc[0, 0], ct.loc[0, 1], ct.loc[1, 0], ct.loc[1, 1]
    print(f"\nsignificant results reaching title/abstract: {d}/{c + d} = {d / (c + d):.0%}")
    print(f"null results reaching title/abstract:        {b}/{a + b} = {b / (a + b):.0%}")
    print(f"raw odds ratio: {(d / c) / (b / a):.2f}")

    res = analyse.primary(df, "prominent")
    print(f"\nPRE-SPECIFIED PRIMARY: {res['method']}")
    print(f"  OR {res['odds_ratio']:.2f} "
          f"[{res['ci'][0]:.2f}, {res['ci'][1]:.2f}], p = {res['pval']:.2e}")
    print("  pre-registered null was OR = 1; the interval "
          + ("includes" if res["ci"][0] <= 1 <= res["ci"][1] else "excludes") + " it")

    sec = analyse.secondary(df)
    s = sec["measured_to_reported"]
    print("\nSECONDARY")
    print(f"  median clocks measured per study: {s['median_clocks_measured']:.0f}")
    print(f"  median fraction reaching the abstract: "
          f"{s['median_fraction_reaching_abstract']:.2f}")
    print(f"  studies reporting every clock they measured: "
          f"{s['studies_reporting_all_measured']} of {s['n_studies']}")

    withheld = ("pending_fulltext conflates results text, tables, supplements and silence, so "
                "scoring it as not-in-main-text would be false for an unknown share of rows")
    print(f"\nWITHHELD  sensitivity_main_text: {withheld}")

    with open(args.out, "w") as fh:
        json.dump({"crosstab": {str(k): v for k, v in ct.to_dict().items()},
                   "primary": res, "secondary": sec,
                   "sensitivity_main_text": {"status": "withheld", "reason": withheld}},
                  fh, indent=2)
    print(f"\nwritten {args.out}")


if __name__ == "__main__":
    main()

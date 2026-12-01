"""Add the columns the frozen analysis expects but that are not extracted yet.

They are created present and empty rather than left absent. Absent, the frozen script either
crashes or skips a branch for the wrong reason; empty, its own guards skip them because there is
genuinely nothing there. Nothing is imputed.
"""
import argparse

import pandas as pd

UNEXTRACTED = {"registry_prespecified": "unclear", "correction_applied": "unclear",
               "effect_size": float("nan"), "ci_low": float("nan"), "ci_high": float("nan"),
               "pval_reported": float("nan")}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    args = ap.parse_args()
    df = pd.read_csv(args.corpus)
    added = [c for c in UNEXTRACTED if c not in df.columns]
    for c in added:
        df[c] = UNEXTRACTED[c]
    df.to_csv(args.corpus, index=False)
    print(f"{len(df.columns)} columns; added {added or 'none'}")


if __name__ == "__main__":
    main()

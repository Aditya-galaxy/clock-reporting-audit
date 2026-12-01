"""Check an extraction table against the codebook before any analysis touches it.

A pre-registered analysis is worth nothing if the data it runs on is malformed, so this runs
first and refuses to pass anything it cannot verify. It checks allowed values, required columns,
the study x clock uniqueness that the schema depends on, and the internal consistency rules that a
tired coder gets wrong: an unreported clock cannot carry a p-value, a significant result cannot
have direction 'none'.
"""
import argparse
import sys

import pandas as pd

ENUMS = {
    "design": {"rct", "single_arm", "other"},
    "clock_generation": {"gen1", "gen2", "pace", "other"},
    "prominence": {"title", "abstract", "results_text", "table", "supplement_only",
                   "measured_unreported"},
    "direction": {"decrease", "increase", "none", "unclear"},
    "significant": {"yes", "no", "unclear"},
    "correction_applied": {"yes", "no", "unclear"},
    "registry_prespecified": {"yes", "no", "no_registry", "unclear"},
}
REQUIRED = ["study_doi", "year", "journal", "design", "n_analysed", "clock",
            "clock_generation", "prominence", "direction", "significant",
            "correction_applied", "registry_prespecified", "source_location", "coder"]


def check(df):
    problems = []
    for col in REQUIRED:
        if col not in df.columns:
            problems.append(f"missing required column: {col}")
    if problems:
        return problems

    for col, allowed in ENUMS.items():
        bad = set(df[col].dropna().unique()) - allowed
        if bad:
            problems.append(f"{col}: values outside the codebook: {sorted(bad)}")

    dupes = df[df.duplicated(["study_doi", "clock"], keep=False)]
    if len(dupes):
        problems.append(f"{len(dupes)} rows duplicate a study_doi x clock pair, which the "
                        f"schema treats as the primary key")

    # An unreported clock cannot have been reported as significant.
    unreported = df.prominence == "measured_unreported"
    if (unreported & (df.significant == "yes")).any():
        problems.append("a clock marked measured_unreported is also marked significant")
    if (unreported & df.pval.notna()).any():
        problems.append("a clock marked measured_unreported carries a p-value")

    # A significant result must have a direction.
    if ((df.significant == "yes") & (df.direction.isin(["none", "unclear"]))).any():
        problems.append("a significant result has direction 'none' or 'unclear'")

    if "ci_low" in df and "ci_high" in df:
        both = df.ci_low.notna() & df.ci_high.notna()
        if (df.loc[both, "ci_low"] > df.loc[both, "ci_high"]).any():
            problems.append("ci_low exceeds ci_high in at least one row")

    for study, grp in df.groupby("study_doi"):
        if grp.n_analysed.nunique() > 1:
            problems.append(f"{study}: n_analysed differs between rows of the same study")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("table")
    args = ap.parse_args()
    df = pd.read_csv(args.table)
    problems = check(df)
    print(f"{len(df)} rows, {df.study_doi.nunique()} studies, {df.clock.nunique()} distinct clocks")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)
    print("extraction table conforms to the codebook")


if __name__ == "__main__":
    main()

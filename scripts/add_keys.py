"""Add the arm and dataset keys the corpus needs to be analysable, and report overlaps.

Two problems the validation step surfaced, neither of them a parsing bug:

1. ARMS. Some papers contribute more than one independent comparison. Anderson et al. (2026)
   ran two separate dosing studies (n=36 and n=43) and Ying et al. (2024) applied their new
   clocks to two different intervention datasets. The codebook's primary key of study x clock is
   therefore wrong: it is study x arm x clock. Left unfixed, every merge and every uniqueness
   check on this corpus silently mishandles those rows.

2. SHARED PARTICIPANTS. Ying et al. (2024) and Clement et al. (2022) report the same
   intervention, the same duration and the same n. Ying re-analysed Clement's cord-plasma
   dataset with new clocks, and the source review tabulates both. Those participants appear
   twice under different study references. A model that clusters on the paper treats them as
   independent, which inflates the effective sample on exactly the rows where one group's result
   is being counted alongside another's re-analysis of it.

   The grouping is a heuristic: identical intervention, duration and n. It is evidence of a
   shared dataset, not proof. Flagged for the analysis to cluster on rather than silently
   dropped, because which arm to keep is a judgement the analysis should make explicitly.
"""
import argparse
import json

import pandas as pd


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--out", default="data/corpus_coded.csv")
    ap.add_argument("--report", default="results/shared_datasets.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus)

    # Arm: a study's distinct (intervention, duration, n) signatures, numbered in table order.
    sig = ["intervention", "duration", "n_analysed"]
    df["arm"] = (df.groupby("study_ref")[sig]
                 .transform(lambda s: s)  # keep columns aligned
                 .astype(str).agg(" | ".join, axis=1))
    arm_no = {}
    for ref, g in df.groupby("study_ref", sort=False):
        for i, a in enumerate(g.arm.drop_duplicates(), start=1):
            arm_no[(ref, a)] = i
    df["arm_no"] = [arm_no[(r, a)] for r, a in zip(df.study_ref, df.arm, strict=True)]
    df["arm_key"] = df.study_ref + " [arm " + df.arm_no.astype(str) + "]"

    # Dataset: the same signature appearing under more than one study reference.
    df["dataset_sig"] = df.arm
    overlap = (df.groupby("dataset_sig").study_ref.nunique()
               .pipe(lambda s: s[s > 1]).index.tolist())
    ids = {s: f"ds{i:02d}" for i, s in enumerate(sorted(df.dataset_sig.unique()), start=1)}
    df["dataset_id"] = df.dataset_sig.map(ids)
    df["dataset_shared"] = df.dataset_sig.isin(overlap)

    dupes = df.groupby(["arm_key", "clock"]).size().pipe(lambda s: s[s > 1])
    report = {
        "arms_per_study": {r: int(g.arm_no.max())
                           for r, g in df.groupby("study_ref") if g.arm_no.max() > 1},
        "shared_datasets": [
            {"dataset_id": ids[s], "signature": s,
             "studies": sorted(df[df.dataset_sig == s].study_ref.unique()),
             "rows": int((df.dataset_sig == s).sum()),
             "clocks_in_common": sorted(
                 set.intersection(*[set(g.clock) for _, g in
                                    df[df.dataset_sig == s].groupby("study_ref")]))}
            for s in overlap],
        "remaining_duplicate_arm_clock_pairs": len(dupes),
    }
    df.drop(columns=["arm", "dataset_sig"]).to_csv(args.out, index=False)
    with open(args.report, "w") as fh:
        json.dump(report, fh, indent=2)

    print(f"{len(df)} rows; {df.arm_key.nunique()} arms over {df.study_ref.nunique()} studies")
    print(f"studies with more than one arm: {report['arms_per_study']}")
    print(f"duplicate arm x clock pairs remaining: {len(dupes)}"
          f"{'  (key is now sound)' if not len(dupes) else ''}")
    print(f"\nshared datasets: {len(overlap)}")
    for d in report["shared_datasets"]:
        print(f"  {d['dataset_id']}  {d['studies']}")
        print(f"      {d['signature']}")
        print(f"      clocks reported by both: {d['clocks_in_common']}")
    print(f"\nrows on shared datasets: {int(df.dataset_shared.sum())} of {len(df)}")
    print(f"written {args.out} and {args.report}")


if __name__ == "__main__":
    main()

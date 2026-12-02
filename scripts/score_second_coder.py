"""Score a returned independent coding sheet against this study's codes.

Reports Cohen's kappa for prominence, names every disagreement, and says plainly whether the
protocol's threshold is met. The protocol commits in advance to revising the codebook and
recoding the corpus if kappa falls below 0.8, so this script is written to be able to deliver
that answer rather than to confirm a hoped-for one.

Disagreements are printed in full, with the abstract sentence this study relied on, so a reader
can judge who was right rather than taking a coefficient on trust.
"""
import argparse
import json
import sys

import pandas as pd


def kappa(a, b):
    labels = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pe = sum((list(a).count(lab) / n) * (list(b).count(lab) / n) for lab in labels)
    return po, pe, (1.0 if pe == 1 else (po - pe) / (1 - pe))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("returned", help="the filled-in coding_sheet.csv")
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--abstracts", default="data/sources/abstracts.json")
    ap.add_argument("--out", default="results/inter_rater_reliability.json")
    args = ap.parse_args()

    them = pd.read_csv(args.returned)
    if "prominence" not in them:
        sys.exit("no prominence column in the returned sheet")
    them = them[them.prominence.notna() & them.prominence.astype(str).str.strip().ne("")]
    if them.empty:
        sys.exit("the returned sheet has no completed rows")

    ours = pd.read_csv(args.corpus)
    # This study writes pending_fulltext where a coder writes not_in_abstract: the same claim,
    # that the clock reaches neither title nor abstract, named for what remains to be done.
    ours["coded"] = ours.prominence.replace({"pending_fulltext": "not_in_abstract"})
    # A study with more than one arm has one row per arm per clock, but one title and one
    # abstract, so prominence is necessarily identical across its arms. Merging without
    # collapsing first fans every multi-arm row out and inflates both the row count and the
    # disagreement list: a 30-row sheet came back as 66 in a dry run. Collapse, and fail loudly
    # if arms ever disagree, which would mean the coder read different text for the same paper.
    g = ours.groupby(["study_ref", "clock"]).coded.nunique()
    if (g > 1).any():
        sys.exit("arms of one study disagree on prominence; the corpus is inconsistent")
    flat = ours.drop_duplicates(["study_ref", "clock"])[
        ["study_ref", "clock", "coded", "prominence_evidence"]]
    j = them.merge(flat, on=["study_ref", "clock"], how="left", validate="one_to_one")
    missing = j[j.coded.isna()]
    if len(missing):
        print(f"warning: {len(missing)} returned rows not found in the corpus")
        j = j[j.coded.notna()]

    theirs = j.prominence.astype(str).str.strip().str.lower().tolist()
    mine = j.coded.astype(str).str.strip().str.lower().tolist()
    po, pe, k = kappa(theirs, mine)
    agree = sum(x == y for x, y in zip(theirs, mine, strict=True))

    print(f"{len(j)} rows coded by both\n")
    print(f"  raw agreement   {agree}/{len(j)} = {po:.1%}")
    print(f"  chance          {pe:.1%}")
    print(f"  Cohen's kappa   {k:.3f}")
    verdict = ("MET" if k >= 0.8 else
               "NOT MET: the codebook must be revised and the corpus recoded")
    print(f"\n  protocol threshold is 0.80 -> {verdict}")

    with open(args.abstracts) as fh:
        json.load(fh)        # presence check; evidence is already carried in the corpus
    dis = j[j.prominence.astype(str).str.strip().str.lower()
            != j.coded.astype(str).str.strip().str.lower()]
    print(f"\n{len(dis)} disagreement(s):")
    for _, r in dis.iterrows():
        print(f"  {r.study_ref} / {r.clock}")
        print(f"      independent coder: {r.prominence}")
        print(f"      this study:        {r.coded}")
        if isinstance(r.prominence_evidence, str) and r.prominence_evidence:
            print(f"      our evidence:      \"{r.prominence_evidence[:150]}\"")
        if isinstance(r.get("note"), str) and str(r.get("note")).strip():
            print(f"      their note:        {r['note']}")

    with open(args.out, "w") as fh:
        json.dump({"n_rows": len(j), "raw_agreement": po, "chance_agreement": pe,
                   "cohens_kappa": k, "threshold": 0.8, "threshold_met": bool(k >= 0.8),
                   "disagreements": dis[["study_ref", "clock", "prominence", "coded"]]
                   .to_dict("records")}, fh, indent=2)
    print(f"\nwritten {args.out}")


if __name__ == "__main__":
    main()

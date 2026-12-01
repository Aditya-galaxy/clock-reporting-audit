"""Code study design from the abstract, because the frozen analysis adjusts for it.

The pre-specified formula includes C(design) and the corpus has no design column: the source
review's tables do not carry one. This is an extraction, not an analysis choice, so adding it
now does not touch the pre-specification. The alternative, dropping the term, would be editing
the frozen model after seeing the data.

Keyword-based and therefore fallible. A randomisation phrase is strong evidence; absence of one
is weaker, so the ambiguous cases land in `other` rather than being forced to `single_arm`.
Counts for each rule are printed so the classification can be checked rather than trusted.
"""
import argparse
import json
import re

import pandas as pd

RCT = re.compile(
    r"randomi[sz]ed|randomi[sz]ation|randomly\s+assigned|placebo[\s\-]controlled|"
    r"cluster[\s\-]randomi|double[\s\-]blind|parallel[\s\-]group|cross[\s\-]over\s+study|"
    r"intention[\s\-]to[\s\-]treat|allocat\w+\s+\(1:1\)|assigned\s+\(1:1\)", re.IGNORECASE)
SINGLE = re.compile(r"single[\s\-]arm|open[\s\-]label\s+single|uncontrolled\s+(?:trial|study)|"
                    r"one[\s\-]group|pre[\s\-]post\s+design", re.IGNORECASE)


def classify(text):
    s, r = bool(SINGLE.search(text)), bool(RCT.search(text))
    if s and not r:
        return "single_arm", "single-arm phrase, no randomisation phrase"
    if r:
        return "rct", "randomisation phrase" + (" (also a single-arm phrase)" if s else "")
    return "other", "neither phrase found"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--abstracts", default="data/sources/abstracts.json")
    ap.add_argument("--out", default="data/corpus_coded.csv")
    ap.add_argument("--report", default="data/sources/design_coding.json")
    args = ap.parse_args()

    with open(args.abstracts) as fh:
        recs = json.load(fh)["records"]
    df = pd.read_csv(args.corpus).fillna({"study_doi": ""})

    per_study, trail = {}, []
    for doi, r in recs.items():
        d, why = classify(r["title"] + " " + r["abstract"])
        per_study[doi] = d
        trail.append({"study_ref": r["study_ref"], "doi": doi, "design": d, "basis": why})
    df["design"] = df.study_doi.map(per_study).fillna("other")
    df.to_csv(args.out, index=False)
    with open(args.report, "w") as fh:
        json.dump({"n": len(trail), "coding": sorted(trail, key=lambda x: x["design"])}, fh,
                  indent=1)

    print("design, by study:")
    print(pd.Series(per_study).value_counts().to_string())
    print("\ndesign, by row:")
    print(df.design.value_counts().to_string())
    print("\nnot coded rct, for inspection:")
    for t in trail:
        if t["design"] != "rct":
            print(f"  {t['design']:11s} {t['study_ref']}  ({t['basis']})")
    print(f"\nwritten {args.out} and {args.report}")


if __name__ == "__main__":
    main()

"""Cross-check the source review's significance coding against the papers' own abstracts.

The audit's outcome variable, `significant`, is Johnson and Sinclair's reading of each paper, not
mine. That is the corpus's deepest dependency: if their tabulation is wrong, the odds ratio is
wrong, and no amount of care in the prominence pass repairs it. Stating the limitation is not
enough when it can be partially tested.

Where a clock appears in a result-stating sentence of its own abstract, that sentence usually
carries a direction and often a p-value. Comparing the two is a real check on an independent
reading, for the subset where one is possible. It cannot check the rows that never reach an
abstract, which is most of them, so this bounds the error rate rather than clearing it.
"""
import argparse
import json
import re
import sys

import pandas as pd

sys.path.insert(0, "scripts")
import clock_aliases as CA

DOWN = re.compile(r"\b(?:decreas\w+|reduc\w+|slow\w+|lower\w*|younger|declin\w+|deceler\w+|"
                  r"improv\w+|attenuat\w+|revers\w+|-\d)", re.IGNORECASE)
UP = re.compile(r"\b(?:increas\w+|accelerat\w+|higher|older|rose|elevat\w+)", re.IGNORECASE)
NULL = re.compile(r"\bno\s+(?:significant|notable|detectable)?\s*"
                  r"(?:difference|change|effect|association)\w*|not\s+significant|"
                  r"non-?significant|unchanged|remained\s+(?:stable|unchanged)|"
                  r"were\s+stable", re.IGNORECASE)
PVAL = re.compile(r"[pP]\s*[=<>]\s*0?\.(\d+)")


def abstract_claim(clock, abstract):
    """Best-effort (direction, significance) for one clock from its abstract sentences."""
    for sent in CA.sentences(abstract):
        if not CA.find(sent).get(clock):
            continue
        is_null = bool(NULL.search(sent))
        m = PVAL.search(sent)
        p = float("0." + m.group(1)) if m else None
        sig = "no" if is_null else ("yes" if (p is not None and p < 0.05) else None)
        if sig is None and not is_null:
            continue
        direction = "none" if is_null else ("decrease" if DOWN.search(sent)
                                            else ("increase" if UP.search(sent) else None))
        return direction, sig, sent[:220]
    return None, None, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--abstracts", default="data/sources/abstracts.json")
    ap.add_argument("--out", default="results/source_extraction_check.json")
    args = ap.parse_args()

    with open(args.abstracts) as fh:
        recs = json.load(fh)["records"]
    df = pd.read_csv(args.corpus).fillna({"study_doi": ""})
    # Multi-arm studies are excluded. One abstract covers every arm, and a sentence cannot be
    # attributed to an arm by pattern alone. Anderson et al. (2026) is the example: its abstract
    # reports a significant decrease in the FTC/TAF arm and no change in the FTC/TDF arm, so an
    # arm-blind check scores the FTC/TDF rows against the FTC/TAF sentence and reports a
    # disagreement that is the checker's error, not the review's. Rather than guess the mapping,
    # the check is restricted to studies with one arm, and the count it covers shrinks honestly.
    multi = df.groupby("study_ref").arm_no.transform("max") > 1
    checkable = df[df.prominence.isin(["title", "abstract"])
                   & df.abstract_result_sentence.astype(bool)
                   & ~multi]

    rows = []
    for _, r in checkable.iterrows():
        rec = recs.get(r.study_doi)
        if not rec:
            continue
        d, s, sent = abstract_claim(r.clock, rec["abstract"])
        if s is None:
            continue
        rows.append({"study_ref": r.study_ref, "clock": r.clock,
                     "review_significant": r.significant, "abstract_significant": s,
                     "review_direction": r.direction, "abstract_direction": d,
                     "agree_significance": r.significant == s,
                     "agree_direction": (d is None or r.direction == d),
                     "sentence": sent})
    out = pd.DataFrame(rows)
    if out.empty:
        sys.exit("no rows were checkable")

    agree = int(out.agree_significance.sum())
    n_multi = int(df.loc[multi, "study_ref"].nunique())
    print(f"rows in the corpus: {len(df)}")
    print(f"excluded for being multi-arm (abstract cannot be split by arm): "
          f"{n_multi} studies, {int(multi.sum())} rows")
    print(f"rows reaching an abstract result sentence: {len(checkable)}")
    print(f"rows where the abstract states a checkable direction or p-value: {len(out)}\n")
    print(f"significance agrees with the review: {agree} of {len(out)} "
          f"({100*agree/len(out):.0f}%)")
    dcheck = out[out.abstract_direction.notna()]
    if len(dcheck):
        da = int(dcheck.agree_direction.sum())
        print(f"direction agrees with the review:   {da} of {len(dcheck)} "
              f"({100*da/len(dcheck):.0f}%)")
    print("\ndisagreements:")
    for _, r in out[~out.agree_significance].iterrows():
        print(f"  {r.study_ref} / {r.clock}: review={r.review_significant} "
              f"abstract={r.abstract_significant}")
        print(f"      \"{r.sentence}\"")
    if out.agree_significance.all():
        print("  none")
    with open(args.out, "w") as fh:
        json.dump({"n_corpus": len(df), "n_checkable": len(out),
                   "significance_agreement": agree / len(out),
                   "rows": rows}, fh, indent=2)
    print(f"\nwritten {args.out}")
    print("This checks only rows that reach an abstract with a stated result. It bounds the")
    print("error in the source review's coding; it does not clear the rows it cannot see.")


if __name__ == "__main__":
    main()

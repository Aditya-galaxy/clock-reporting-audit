"""Build a blinded packet so an independent coder can double-code a sample of the corpus.

The protocol pre-registers a double-coded 20% with Cohen's kappa. That has been done, but by the
same person who wrote the matcher, so the figure is regex-against-reader rather than inter-rater
reliability. This packet exists to replace it with the real thing.

What blinding means here, and why each piece is withheld:

  significance is withheld     The protocol requires prominence to be coded in a pass separate
                               from significance, so a coder deciding "was this in the abstract"
                               has not just read the p-value.
  direction is withheld        Same reason; it signals the result.
  the machine's codes are      An anchor is the main threat to an independent pass. The coder
  withheld                     never sees what this study concluded for any row.
  effect sizes are withheld    Same reason.

A fresh random sample is drawn with a different seed from the one used for the first
double-coding, so the result is new evidence rather than a re-check of rows already inspected.

The sample is 20% of the first corpus, which is where the primary estimate comes from. Coding the
second corpus to the same standard is a later pass and is named as such in the instructions
rather than quietly skipped.
"""
import argparse
import json
import sys
import textwrap

import pandas as pd

SEED = 424242          # deliberately not the 20261201 used for the first double-coding


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--abstracts", default="data/sources/abstracts.json")
    ap.add_argument("--frac", type=float, default=0.20)
    ap.add_argument("--out-dir", default="second_coder")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus)
    with open(args.abstracts) as fh:
        recs = json.load(fh)["records"]

    # Sample at the study x clock level, not the row level. A study with several arms has one
    # row per arm per clock but a single title and abstract, so prominence is a property of the
    # paper. Sampling rows put the same study and clock on the sheet twice and would have asked
    # the coder to judge identical text twice, which wastes their time and inflates agreement.
    units = df.drop_duplicates(["study_ref", "clock"])[["study_ref", "clock", "study_doi"]]
    sample = (units.sample(frac=args.frac, random_state=SEED)
              .sort_values(["study_ref", "clock"]).reset_index(drop=True))

    # The sheet the coder fills in. Nothing here reveals a result or this study's own code.
    sheet = sample[["study_ref", "clock"]].copy()
    sheet.insert(0, "row_id", [f"R{i + 1:03d}" for i in range(len(sheet))])
    sheet["prominence"] = ""
    sheet["in_result_sentence"] = ""
    sheet["note"] = ""
    sheet.to_csv(f"{args.out_dir}/coding_sheet.csv", index=False)

    # A real check, not a name check: the columns the coder fills must leave the packet empty,
    # and no column carried over from the corpus may be one that states a result. The first
    # version of this guard compared names only and fired on the blank input columns, which is
    # the wrong failure: "prominence" as an empty column for the coder is the whole point.
    FILL_IN = {"prominence", "in_result_sentence", "note"}
    RESULT_BEARING = {"significant", "direction", "abstract_result_sentence",
                      "prominence_evidence", "effect_size", "pval_reported", "pval",
                      "ci_low", "ci_high", "correction_applied"}
    carried = set(sheet.columns) - FILL_IN - {"row_id"}
    if carried & RESULT_BEARING:
        sys.exit(f"packet would leak a result via {sorted(carried & RESULT_BEARING)}")
    nonempty = [c for c in FILL_IN if c in sheet and sheet[c].astype(str).str.strip().ne("").any()]
    if nonempty:
        sys.exit(f"columns the coder should fill are not empty: {nonempty}")

    # The reading material, grouped by study so each abstract is read once.
    with open(f"{args.out_dir}/abstracts_to_read.md", "w") as fh:
        fh.write("# Abstracts for coding\n\nOne section per study. Code every clock listed "
                 "under each heading. Nothing here states whether a clock moved.\n")
        joined = sheet.merge(sample, on=["study_ref", "clock"], validate="one_to_one")
        for ref, g in joined.groupby("study_ref"):
            rec = recs.get(g.study_doi.iloc[0])
            if not rec:
                continue
            fh.write(f"\n---\n\n## {ref}\n\n")
            fh.write("**Rows to code:** "
                     + ", ".join(f"`{r.row_id}` {r.clock}" for r in g.itertuples()) + "\n\n")
            fh.write(f"**Title.** {rec['title']}\n\n")
            fh.write("**Abstract.** " + "\n".join(textwrap.wrap(rec["abstract"], 96)) + "\n")

    print(f"{len(sheet)} rows, {sheet.study_ref.nunique()} studies, "
          f"{sheet.clock.nunique()} clocks")
    print(f"  {args.out_dir}/coding_sheet.csv")
    print(f"  {args.out_dir}/abstracts_to_read.md")
    print(f"seed {SEED}, distinct from the first double-coding's {20261201}")
    overlap = set(zip(sample.study_ref, sample.clock, strict=True)) & set(
        zip(*pd.read_csv("data/validation/handcoded_sample.csv")[["study_ref", "clock"]]
            .T.values, strict=True))
    print(f"rows shared with the first double-coded sample: {len(overlap)} of {len(sheet)}")
    if len(overlap) > 0.5 * len(sheet):
        sys.exit("too much overlap with the first sample to count as independent evidence")


if __name__ == "__main__":
    main()

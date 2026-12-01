"""Compare the machine prominence pass against a hand-coded 20% sample.

What this does and does not establish, because the difference matters:

IT TESTS whether the regex finds what a careful reader finds in the same text, and whether the
result-sentence flag matches a reader's judgement of whether a sentence states an outcome. A
disagreement means the pattern is wrong.

IT DOES NOT establish inter-rater reliability. One person wrote the matcher and the hand codes,
so a shared misreading would agree with itself. The protocol's kappa clause was written for two
independent coders and this is not that. Reported as what it is.
"""
import argparse
import sys

import pandas as pd


def kappa(a, b):
    """Cohen's kappa for two equal-length label sequences."""
    labels = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pe = sum((list(a).count(lab) / n) * (list(b).count(lab) / n) for lab in labels)
    return po, pe, 1.0 if pe == 1 else (po - pe) / (1 - pe)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--coded", default="data/corpus_coded.csv")
    ap.add_argument("--hand", default="data/validation/handcoded_sample.csv")
    args = ap.parse_args()

    m = pd.read_csv(args.coded)
    h = pd.read_csv(args.hand)
    # Prominence is a property of the title and abstract, so a study's arms must share it.
    # Collapse to one row per study x clock and fail loudly if they ever disagree.
    cols = ["prominence", "abstract_result_sentence"]
    g = m.groupby(["study_ref", "clock"])[cols].nunique()
    if (g > 1).any().any():
        sys.exit("arms of one study disagree on prominence; the coder read different text")
    flat = m.drop_duplicates(["study_ref", "clock"])[["study_ref", "clock", *cols]]
    j = h.merge(flat, on=["study_ref", "clock"], how="left", validate="one_to_one")
    if j.prominence.isna().any():
        sys.exit(f"{j.prominence.isna().sum()} hand-coded rows not found in the machine output")

    print(f"sample: {len(j)} study x clock rows\n")
    for field, hcol, mcol in [("prominence", "hand_prominence", "prominence"),
                              ("result sentence", "hand_result_sentence",
                               "abstract_result_sentence")]:
        hv = j[hcol].astype(str).tolist()
        mv = j[mcol].astype(str).tolist()
        po, pe, k = kappa(hv, mv)
        agree = sum(x == y for x, y in zip(hv, mv, strict=True))
        print(f"{field:16s} agreement {agree}/{len(j)} ({100*po:.0f}%)  "
              f"chance {100*pe:.0f}%  kappa {k:.3f}")
        for _, r in j[j[hcol].astype(str) != j[mcol].astype(str)].iterrows():
            print(f"    DISAGREE {r.study_ref} / {r.clock}: "
                  f"hand={r[hcol]} machine={r[mcol]}  {r.get('note','')}")
    print("\nkappa here measures regex-versus-reader on the same text, by one person.")
    print("It is not inter-rater reliability and does not discharge the protocol's")
    print("two-coder requirement. An independent coder is still needed.")


if __name__ == "__main__":
    main()

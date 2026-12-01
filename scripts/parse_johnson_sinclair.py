"""Turn Johnson and Sinclair's four tables into study x clock rows.

Their review (Front Genet 2026;17:1836446) tabulates, for 43 intervention studies, which
next-generation clocks were tested and what each one did, coded as a down arrow, an up arrow or
an X. That gives two of the fields this audit needs, already extracted by someone else, for free:
which clocks a study measured, and what each one showed.

**It does not give prominence**, which is the point of the audit and still requires reading each
paper. And one limitation has to be carried forward loudly: the tables cover *next-generation*
clocks only. A study that also ran Horvath or Hannum and buried them is invisible here, so the
measured-clock denominator from this source is a floor, not a count.
"""
import argparse
import json
import re

import pandas as pd

# Normalised name -> generation. The review's spelling varies ("DNAm Phenoage"), so match loosely.
CLOCKS = {
    "PCPhenoAge":  (r"PC\s*DNAm\s*PhenoAge", "gen2"),
    "PCGrimAge":   (r"PC\s*GrimAge", "gen2"),
    "GrimAgeV2":   (r"GrimAge\s*2", "gen2"),
    "PhenoAge":    (r"DNAm\s*PhenoAge", "gen2"),
    "GrimAge":     (r"GrimAge", "gen2"),
    "DunedinPACE": (r"DunedinPACE", "pace"),
    "SystemsAge":  (r"Systems\s*Age", "gen2"),
    "OMICmAge":    (r"OMICmAge", "gen2"),
    "InflammAge":  (r"InflammAge", "gen2"),
    "CausAge":     (r"CausAge", "other"),
    "DamAge":      (r"DamAge", "other"),
    "AdaptAge":    (r"AdaptAge", "other"),
    "FitAge":      (r"FitAge", "other"),
}
# Longest patterns first so "PC GrimAge" is not swallowed by "GrimAge".
ORDER = ["PCPhenoAge", "PCGrimAge", "GrimAgeV2", "PhenoAge", "GrimAge", "DunedinPACE",
         "SystemsAge", "OMICmAge", "InflammAge", "CausAge", "DamAge", "AdaptAge", "FitAge"]

ARROW = {"↓": ("decrease", "yes"), "↑": ("increase", "yes"), "X": ("none", "no")}


def parse_clock_cell(text):
    """Yield (clock, direction, significant) for each clock named in one table cell."""
    remaining = text
    found = []
    for name in ORDER:
        pattern, _gen = CLOCKS[name]
        m = re.search(pattern + r"\s*:\s*([↓↑X])", remaining, re.IGNORECASE)
        if m:
            direction, significant = ARROW[m.group(1).upper() if m.group(1) == "x" else m.group(1)]
            found.append((name, direction, significant))
            remaining = remaining[:m.start()] + remaining[m.end():]
    leftover = re.findall(r"([A-Za-z][A-Za-z0-9 ]{2,20})\s*:\s*[↓↑X]", remaining)
    return found, [s.strip() for s in leftover]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("raw", help="JSON dumped from the review's HTML tables")
    ap.add_argument("--out", default="data/corpus_johnson_sinclair.csv")
    args = ap.parse_args()

    with open(args.raw) as fh:
        raw = json.load(fh)
    # The fetcher wraps its rows in a dict carrying the source URL and DOI, so the provenance
    # travels with the data. Accept either that shape or a bare list of rows, because an earlier
    # version of the fetcher wrote the bare list and files in that shape may still be around.
    if isinstance(raw, dict):
        raw = raw["rows"]
    rows, unmatched = [], []
    for rec in raw:
        cell = (rec.get("Next-generation clocks tested")
                or rec.get("Next-generation clock(s) tested", ""))
        n = rec.get("Subject number") or rec.get("Subject #") or ""
        # Table 3's header is mislabelled: "Subject #" holds n, "Subject number" holds status.
        if not str(n).strip().isdigit():
            n = rec.get("Subject #", "")
        found, leftover = parse_clock_cell(cell)
        unmatched.extend(leftover)
        for clock, direction, significant in found:
            rows.append({
                "source_review": "johnson_sinclair_2026",
                "study_ref": rec["References"],
                "intervention": rec["Intervention"],
                "duration": rec["Duration"],
                "n_analysed": int(n) if str(n).strip().isdigit() else None,
                "clock": clock,
                "clock_generation": CLOCKS[clock][1],
                "direction": direction,
                "significant": significant,
                "prominence": "",          # requires reading the paper
                "study_doi": "",           # to be resolved
                "source_location": "Johnson & Sinclair 2026, Tables 1-4",
            })
    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)

    print(f"{len(raw)} table rows -> {len(df)} study x clock rows")
    print(f"distinct study references: {df.study_ref.nunique()}")
    print(f"distinct clocks: {df.clock.nunique()}")
    print("\nclocks measured, by frequency:")
    for clock, k in df.clock.value_counts().items():
        sig = int((df[df.clock == clock].significant == "yes").sum())
        print(f"  {clock:13s} measured {k:3d}  moved {sig:3d}  ({100*sig/k:4.0f}%)")
    if unmatched:
        print(f"\nUNMATCHED clock labels needing a codebook entry: {sorted(set(unmatched))}")
    else:
        print("\nevery clock label in the tables matched the codebook")
    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()

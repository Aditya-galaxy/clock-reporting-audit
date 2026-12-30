"""How much independent evidence does corpus 2 actually carry?

Section 5 reports that 7 of TranslAGE's 20 codeable publications are also in corpus 1. That is the
overlap of the corpus. It is not the overlap of the evidence: a publication only informs the
within-publication test if its clocks vary in BOTH significance and prominence, and most do not.

This script counts the publications that carry within-publication information, and how many of
those corpus 1 already contains, so the "not a replication" statement in README and FINDINGS rests
on code rather than on an assertion.
"""
import os
import pandas as pd

R = os.path.join(os.path.dirname(__file__), "..")
c1 = pd.read_csv(f"{R}/data/corpus_coded.csv")
c2 = pd.read_csv(f"{R}/data/corpus_translage_coded.csv")

c1_pmids = set(c1.pmid.dropna().astype(str).str.strip()) - {""}
c2["pmid"] = c2.pmid.astype(str).str.strip()

informative, uninformative = [], []
for pmid, rows in c2.groupby("pmid"):
    if rows.sig.nunique() > 1 and rows.prominent.nunique() > 1:
        informative.append(pmid)
    else:
        uninformative.append(pmid)

overlap = sorted(p for p in informative if p in c1_pmids)
fresh = sorted(p for p in informative if p not in c1_pmids)

print(f"corpus 1: {len(c1_pmids)} publications")
print(f"corpus 2: {c2.pmid.nunique()} publications, {len(c2)} rows")
print(f"  overlap of the corpus:   {len(set(c2.pmid) & c1_pmids)} of {c2.pmid.nunique()}")
print(f"  carry within-publication information: {len(informative)}")
print(f"    already in corpus 1: {len(overlap)}  {overlap}")
print(f"    new:                 {len(fresh)}  {fresh}")
for pmid in fresh:
    rows = c2[c2.pmid == pmid]
    sp = int(((rows.sig == 1) & (rows.prominent == 1)).sum())
    np_ = int(((rows.sig == 0) & (rows.prominent == 1)).sum())
    arrow = "with the hypothesis" if sp > np_ else "against the hypothesis"
    print(f"      PMID {pmid}: significant+prominent={sp}, null+prominent={np_}  ({arrow})")
print()
print(f"So the evidence overlap is {len(overlap)} of {len(informative)}, not "
      f"{len(set(c2.pmid) & c1_pmids)} of {c2.pmid.nunique()}.")

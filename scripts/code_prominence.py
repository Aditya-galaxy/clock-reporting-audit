"""Code the title and abstract tier of `prominence` from PubMed metadata.

What this pass can and cannot decide, stated up front because the distinction is the whole value
of doing it this way:

CAN decide, mechanically and reproducibly from a public record:
  - `title`    a clock is named in the title
  - `abstract` a clock is named in the abstract
  - whether an abstract mention sits in a sentence that states a result, as opposed to a methods
    list ("we computed Horvath, Hannum and PhenoAge"). Counting a methods list as emphasis would
    wash the audit's signal toward null.

CANNOT decide: anything below the abstract. results_text, table, supplement_only and
measured_unreported need the full paper. Those rows are left `pending_fulltext`, not guessed.

Two findings fall out of the pass rather than being sought:
  1. Clocks named in an abstract that the source review's tables do not list. The review covers
     next-generation clocks only, so these recover part of the denominator its scope hides.
  2. Studies whose abstract reports an aging result in generic words ("epigenetic age decreased")
     without naming which clock produced it. That is unfalsifiable reporting and is counted.
"""
import argparse
import json
import re
import sys

import pandas as pd

sys.path.insert(0, "scripts")
import clock_aliases as CA

# Words that make a sentence a claim about an outcome rather than a list of what was measured.
RESULT = re.compile(
    r"\b(?:signific\w*|reduc\w+|decreas\w+|increas\w+|slow\w+|revers\w+|younger|older|"
    r"improv\w+|attenuat\w+|lower\w*|high\w+|chang\w+|accelerat\w+|decelerat\w+|"
    r"no\s+(?:effect|difference|change)|unchanged|p\s*[=<>]|p-value|95%\s*CI|"
    r"beta\s*=|β\s*=|d\s*=|yielded|associat\w+)\b", re.IGNORECASE)
# Words that mark a sentence as describing what was measured.
METHODS = re.compile(
    r"\b(?:we\s+(?:computed|calculated|measured|assessed|estimated|derived|used|applied)|"
    r"were\s+(?:computed|calculated|measured|assessed|estimated|derived)|"
    r"using|clocks?\s+(?:were|was)\s+(?:computed|calculated|measured)|"
    r"outcomes?\s+(?:were|included)|included?\s+the\s+following)\b", re.IGNORECASE)


def resolve_alias(clock, measured_in_study):
    """Which name a study's abstract would plausibly use for this tabulated clock.

    The source review labels some clocks by their principal-component variant where the paper's
    own abstract uses the base name. Two cases in this corpus, both verifiable:

      Van Damme et al. (2026): the review tabulates "PC GrimAge"; the paper's abstract is about
      "the GrimAge clock" throughout and reports "highly reproducible GrimAge estimates
      (<2 months measurement error)", which is the property PC clocks were built for.

      Bischoff-Ferrari et al. (2025): the review tabulates "PC DNAm PhenoAge: down, GrimAge2:
      down, DunedinPACE: down, PC GrimAge: X"; the abstract reports "Omega-3 alone slowed the
      DNAm clocks PhenoAge, GrimAge2 and DunedinPACE". The significance pattern matches
      one-to-one, so the review's PC labels and the abstract's base labels are the same clocks.

    The rule, applied uniformly rather than to those two studies by name: a PC-variant row may
    also be matched by its base name ONLY when that study has no separate row for the base
    clock. Where the review lists both, they are different measurements and must stay distinct,
    which is coding rule 4 in the codebook.

    Left as pending_fulltext, these rows were false negatives. Two of the three are significant,
    so the error ran against the audit's hypothesis and the published odds ratio was too low.
    """
    if not clock.startswith("PC"):
        return [clock]
    base = clock[2:]
    if base in measured_in_study:
        return [clock]          # the review lists both; keep them separate
    return [clock, base]        # only the PC variant is tabulated; the abstract's base name is it


def classify(clock, title, abstract, measured_in_study=frozenset()):
    """Return (prominence, in_result_sentence, evidence) for one clock in one paper."""
    names = resolve_alias(clock, measured_in_study)
    t_hits = CA.find(title)
    if any(t_hits.get(n) for n in names):
        return "title", True, "title"
    a_all = CA.find(abstract)
    hits = [n for n in names if a_all.get(n)]
    if not hits:
        return "pending_fulltext", False, ""
    clock = hits[0]
    best = (False, False, "")
    for sent in CA.sentences(abstract):
        if not CA.find(sent).get(clock):
            continue
        res, meth = bool(RESULT.search(sent)), bool(METHODS.search(sent))
        # A sentence that both lists methods and states a result still counts as a result.
        if res:
            return "abstract", True, sent[:300]
        if not best[2]:
            best = (True, False, sent[:300])
        if meth and not best[1]:
            best = (True, False, sent[:300])
    return "abstract", best[1], best[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_johnson_sinclair.csv")
    ap.add_argument("--abstracts", default="data/sources/abstracts.json")
    ap.add_argument("--out", default="data/corpus_coded.csv")
    ap.add_argument("--extra", default="results/abstract_only_findings.json")
    args = ap.parse_args()

    with open(args.abstracts) as fh:
        recs = json.load(fh)["records"]
    df = pd.read_csv(args.corpus).fillna({"study_doi": ""})

    # Which clocks the review tabulates for each study, so a PC row knows whether its base
    # clock is separately listed.
    measured = df.groupby("study_doi").clock.apply(frozenset).to_dict()

    prom, insent, evid, pmid_col, jrn = [], [], [], [], []
    for _, r in df.iterrows():
        rec = recs.get(r.study_doi)
        if not rec:
            prom.append("pending_fulltext")
            insent.append(False)
            evid.append("")
            pmid_col.append("")
            jrn.append("")
            continue
        p, s, e = classify(r.clock, rec["title"], rec["abstract"],
                           measured.get(r.study_doi, frozenset()))
        prom.append(p)
        insent.append(s)
        evid.append(e)
        pmid_col.append(rec["pmid"])
        jrn.append(rec["journal"])
    df["prominence"] = prom
    df["abstract_result_sentence"] = insent
    df["prominence_evidence"] = evid
    df["pmid"] = pmid_col
    df["journal"] = jrn
    df["prominence_coder"] = "machine_v1"
    df.to_csv(args.out, index=False)

    # Finding 1: clocks in an abstract that the review's tables never list for that study.
    tabled = df.groupby("study_doi").clock.apply(set).to_dict()
    extra, generic_only = [], []
    for doi, rec in recs.items():
        named = set(CA.find(rec["title"])) | set(CA.find(rec["abstract"]))
        missed = named - tabled.get(doi, set())
        if missed:
            extra.append({"study_ref": rec["study_ref"], "doi": doi,
                          "clocks_in_abstract_not_in_review_table": sorted(missed),
                          "generations": {c: CA.CLOCKS[c][1] for c in sorted(missed)}})
        if not named and CA.GENERIC.search(rec["abstract"]):
            generic_only.append({"study_ref": rec["study_ref"], "doi": doi,
                                 "title": rec["title"]})

    with open(args.extra, "w") as fh:
        json.dump({"clocks_hidden_by_review_scope": extra,
                   "abstracts_with_generic_aging_claim_and_no_named_clock": generic_only},
                  fh, indent=1)

    n = len(df)
    print(f"{n} rows coded\n")
    print(df.prominence.value_counts().to_string())
    reached = df[df.prominence.isin(["title", "abstract"])]
    print(f"\nreached title or abstract: {len(reached)} of {n} ({100*len(reached)/n:.0f}%)")
    print(f"  of those, in a result-stating sentence: {reached.abstract_result_sentence.sum()}")
    print(f"\nstudies with clocks the review's tables omit: {len(extra)}")
    g1 = sum(1 for e in extra for c in e["clocks_in_abstract_not_in_review_table"]
             if CA.CLOCKS[c][1] == "gen1")
    print(f"  first-generation clocks so recovered: {g1}")
    print(f"abstracts claiming an aging result with no clock named: {len(generic_only)}")
    print(f"\nwritten {args.out} and {args.extra}")


if __name__ == "__main__":
    main()

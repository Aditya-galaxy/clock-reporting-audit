"""Take study design from NLM's indexed publication types, not from my keywords.

Keyword coding of design put Corley et al. (2026) and Bischoff-Ferrari et al. (2025) in `other`.
Both are substudies of large randomised trials (REPRIEVE and DO-HEALTH); their abstracts simply
do not repeat the randomisation language. That is a systematic failure mode, not noise: post-hoc
analyses of trials are exactly the papers whose abstracts describe the substudy rather than the
parent design, and they are a large share of this corpus.

PubMed's PublicationType is assigned by NLM indexers from the full paper. It is an independent,
curated judgement, so it replaces the keyword pass rather than supplementing it. Where NLM has
not indexed a design, the keyword result is kept as a fallback and the row says which was used.
"""
import argparse
import json
import re
import shutil
import ssl
import subprocess
import urllib.request

import pandas as pd

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "clock-reporting-audit"
UA = "clock-reporting-audit/0.1 (research; contact via repository)"
RCT_TYPES = {"Randomized Controlled Trial", "Controlled Clinical Trial",
             "Pragmatic Clinical Trial", "Equivalence Trial"}
TRIAL_TYPES = {"Clinical Trial", "Clinical Trial, Phase I", "Clinical Trial, Phase II",
               "Clinical Trial, Phase III", "Clinical Trial, Phase IV",
               "Observational Study", "Comparative Study"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as fh:
            return fh.read().decode("utf-8", "replace")
    except (urllib.error.URLError, ssl.SSLError):
        if shutil.which("curl") is None:
            return ""
        done = subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA, url],
                              capture_output=True, check=False)
        return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_coded.csv")
    ap.add_argument("--out", default="data/corpus_coded.csv")
    ap.add_argument("--report", default="data/sources/publication_types.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus).fillna({"pmid": 0})
    pmids = sorted({str(int(p)) for p in df.pmid if str(p) not in ("0", "nan", "")})
    # efetch takes a comma-separated id list, so one request covers the corpus.
    xml = get(f"{EUTILS}/efetch.fcgi?db=pubmed&retmode=xml&tool={TOOL}&id={','.join(pmids)}")
    arts = re.findall(r"<PubmedArticle>.*?</PubmedArticle>", xml, re.DOTALL)
    print(f"{len(arts)} records returned for {len(pmids)} PMIDs")

    types, trail = {}, []
    for a in arts:
        pm = re.search(r"<PMID[^>]*>(\d+)</PMID>", a)
        tl = [re.sub(r"\s+", " ", t).strip()
              for t in re.findall(r"<PublicationType[^>]*>(.*?)</PublicationType>", a, re.DOTALL)]
        if not pm:
            continue
        types[pm.group(1)] = tl

    old = df[["study_ref", "pmid", "design"]].drop_duplicates()
    new, basis = {}, {}
    for _, r in old.iterrows():
        pm = str(int(r.pmid)) if str(r.pmid) not in ("0", "nan", "") else ""
        tl = types.get(pm, [])
        # NLM's controlled vocabulary has no single-arm publication type, so it cannot
        # express that design and will index a single-arm substudy under its parent trial's
        # type. Loh et al. (2023) calls itself a "single-arm pilot study" and Carreras-Gallo
        # et al. (2025) says "single-arm clinical trial" in its title, yet NLM gives them
        # "Randomized Controlled Trial" and "Clinical Trial". Where the authors describe their
        # own design in those words, that is the more specific claim and it wins. This is the
        # only category where the abstract overrides NLM, and only because NLM cannot say it.
        if r.design == "single_arm":
            new[r.study_ref] = "single_arm"
            basis[r.study_ref] = f"authors say single-arm; NLM types {tl}"
        elif set(tl) & RCT_TYPES:
            new[r.study_ref], basis[r.study_ref] = "rct", f"NLM: {sorted(set(tl) & RCT_TYPES)}"
        elif set(tl) & TRIAL_TYPES:
            new[r.study_ref], basis[r.study_ref] = ("other",
                                                    f"NLM: {sorted(set(tl) & TRIAL_TYPES)}")
        else:
            new[r.study_ref] = r.design
            basis[r.study_ref] = f"keyword fallback ({r.design}); NLM types {tl}"
        trail.append({"study_ref": r.study_ref, "pmid": pm, "publication_types": tl,
                      "design_keyword": r.design, "design_final": new[r.study_ref],
                      "basis": basis[r.study_ref]})

    changed = [t for t in trail if t["design_keyword"] != t["design_final"]]
    df["design_keyword"] = df.design
    df["design"] = df.study_ref.map(new)
    df["design_basis"] = df.study_ref.map(basis)
    df.to_csv(args.out, index=False)
    with open(args.report, "w") as fh:
        json.dump({"n": len(trail), "n_changed": len(changed), "coding": trail}, fh, indent=1)

    print("\ndesign by study, after NLM types:")
    print(pd.Series(new).value_counts().to_string())
    print(f"\n{len(changed)} studies reclassified:")
    for t in changed:
        print(f"  {t['study_ref']:32s} {t['design_keyword']} -> {t['design_final']}"
              f"   {t['basis']}")
    print(f"\nwritten {args.out} and {args.report}")


if __name__ == "__main__":
    main()

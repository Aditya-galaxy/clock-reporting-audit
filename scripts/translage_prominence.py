"""The outcome-reporting-bias test, with the outcome measured independently of the paper.

This is the analysis the TranslAGE corpus makes possible and the first corpus does not.

In the Johnson and Sinclair corpus, both what a study measured and whether it moved come from a
reviewer reading the papers. The audit's deepest limitation is that its outcome variable is
someone else's reading of the thing being audited.

TranslAGE computed all 16 clocks uniformly for every study from the data. So here:

  measured    complete by construction; all 16 clocks exist for every arm
  significant from the uniform re-analysis, owing nothing to what the paper said
  prominent   from the paper's own title and abstract

Only the last comes from the publication. That is the structure of Chan et al. (2004): what was
there, against what was said.

Unit of analysis. Several arms share one publication and one abstract, so prominence cannot be
attributed to an arm. Rows are aggregated to publication x clock, with the clock counted as
having responded if it responded in any arm of that publication, which is the claim a paper
would make. Arms from private datasets have no publication and are excluded; they are counted
and reported rather than dropped silently.
"""
import argparse
import json
import os
import re
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clock_aliases as CA
from code_prominence import METHODS, RESULT, resolve_alias  # noqa: F401

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "clock-reporting-audit"
UA = "clock-reporting-audit/0.1 (research; contact via repository)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as fh:
            return fh.read().decode("utf-8", "replace")
    except (urllib.error.URLError, ssl.SSLError):
        done = subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA, url],
                              capture_output=True, check=False)
        return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""


def record(pmid):
    xml = get(f"{EUTILS}/efetch.fcgi?db=pubmed&id={pmid}&retmode=xml&tool={TOOL}")
    if not xml:
        return None

    def strip(s):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()

    t = re.search(r"<ArticleTitle[^>]*>(.*?)</ArticleTitle>", xml, re.S)
    parts = []
    for attrs, body in re.findall(r"<AbstractText([^>]*)>(.*?)</AbstractText>", xml, re.S):
        lab = re.search(r'Label="([^"]*)"', attrs)
        parts.append(f"{lab.group(1)}: {strip(body)}" if lab else strip(body))
    return {"pmid": str(pmid), "title": strip(t.group(1)) if t else "",
            "abstract": " ".join(parts)}


def classify(clock, title, abstract, measured):
    """Same rules as the first corpus: title beats abstract, result sentence beats methods list."""
    names = resolve_alias(clock, measured)
    if any(CA.find(title).get(n) for n in names):
        return "title", True, "title"
    found = CA.find(abstract)
    hits = [n for n in names if found.get(n)]
    if not hits:
        return "not_in_abstract", False, ""
    for sent in CA.sentences(abstract):
        if any(CA.find(sent).get(n) for n in names) and RESULT.search(sent):
            return "abstract", True, sent[:300]
    return "abstract", False, ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_translage.csv")
    ap.add_argument("--out", default="data/corpus_translage_coded.csv")
    ap.add_argument("--abstracts", default="data/sources/translage/abstracts.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus).fillna({"pmid": ""})
    df["pmid"] = df.pmid.apply(lambda x: "" if x == "" else str(int(float(x))))
    linked = df[df.pmid != ""]
    print(f"{len(df)} rows; {len(linked)} have a publication, "
          f"{len(df) - len(linked)} are private datasets with none")

    recs = {}
    for pmid in sorted(linked.pmid.unique()):
        r = record(pmid)
        time.sleep(0.4)
        if r and r["abstract"]:
            recs[pmid] = r
            print(f"  ok  {pmid}  {r['title'][:68]}")
        else:
            print(f"  --  {pmid}  no abstract")
    with open(args.abstracts, "w") as fh:
        json.dump({"n": len(recs), "records": recs}, fh, indent=1)

    # Aggregate arms to publication x clock: responded in any arm of that publication.
    agg = (linked.groupby(["pmid", "clock", "clock_generation"])
           .agg(significant=("significant", lambda s: "yes" if (s == "yes").any() else "no"),
                n_arms=("study_ref", "nunique"),
                arms=("study_ref", lambda s: "; ".join(sorted(set(s)))))
           .reset_index())
    agg = agg[agg.pmid.isin(recs)]
    measured_by_pub = agg.groupby("pmid").clock.apply(frozenset).to_dict()

    prom, insent, evid = [], [], []
    for _, r in agg.iterrows():
        p, s, e = classify(r.clock, recs[r.pmid]["title"], recs[r.pmid]["abstract"],
                           measured_by_pub[r.pmid])
        prom.append(p)
        insent.append(s)
        evid.append(e)
    agg["prominence"] = prom
    agg["abstract_result_sentence"] = insent
    agg["prominence_evidence"] = evid
    agg["prominent"] = agg.prominence.isin(["title", "abstract"]).astype(int)
    agg["sig"] = (agg.significant == "yes").astype(int)
    agg.to_csv(args.out, index=False)

    ct = pd.crosstab(agg.sig, agg.prominent)
    print(f"\n{len(agg)} publication x clock rows over {agg.pmid.nunique()} publications\n")
    print(ct.to_string())
    a, b = int(ct.loc[0, 0]), int(ct.loc[0, 1])
    c, d = int(ct.loc[1, 0]), int(ct.loc[1, 1])
    print(f"\nclocks that moved and reached the abstract: {d}/{c + d} = {d / (c + d):.0%}")
    print(f"clocks that did not move and reached it:    {b}/{a + b} = {b / (a + b):.0%}")
    if b and c:
        print(f"raw odds ratio: {(d * a) / (c * b):.2f}")
    print(f"\nwritten {args.out}")


if __name__ == "__main__":
    main()

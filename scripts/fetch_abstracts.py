"""Fetch each study's title and abstract from PubMed, keyed by the verified DOI.

Why this matters for the audit rather than being a convenience: the protocol's primary
prominence collapse is title+abstract versus everything else. Titles and abstracts are public,
structured metadata, so that tier can be extracted mechanically and re-extracted by anyone from
the DOI list. The alternative is one person reading 41 papers and judging, which is what the
protocol's Cohen's kappa clause exists to patch. Machine extraction does not need patching for
the boundary it covers.

No contact address is sent to NCBI. The polite-use parameter is optional and the repository is a
public point of contact; a personal email in request logs is not.
"""
import argparse
import json
import re
import shutil
import ssl
import subprocess
import time
import urllib.parse
import urllib.request

import pandas as pd

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
TOOL = "clock-reporting-audit"
UA = "clock-reporting-audit/0.1 (research; contact via repository)"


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


def pmid_for(doi):
    q = urllib.parse.quote(f'"{doi}"[AID] OR "{doi}"[DOI]')
    xml = get(f"{EUTILS}/esearch.fcgi?db=pubmed&retmode=json&tool={TOOL}&term={q}")
    try:
        ids = json.loads(xml)["esearchresult"]["idlist"]
    except (json.JSONDecodeError, KeyError):
        return None
    return ids[0] if len(ids) == 1 else (ids[0] if ids else None)


def record(pmid):
    xml = get(f"{EUTILS}/efetch.fcgi?db=pubmed&id={pmid}&retmode=xml&tool={TOOL}")
    if not xml:
        return None

    def strip(s):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()

    t = re.search(r"<ArticleTitle[^>]*>(.*?)</ArticleTitle>", xml, re.DOTALL)
    # Structured abstracts carry a Label per section; keep the labels, they locate a result.
    secs = re.findall(r'<AbstractText([^>]*)>(.*?)</AbstractText>', xml, re.DOTALL)
    parts = []
    for attrs, body in secs:
        lab = re.search(r'Label="([^"]*)"', attrs)
        txt = strip(body)
        parts.append(f"{lab.group(1)}: {txt}" if lab else txt)
    j = re.search(r"<Title>(.*?)</Title>", xml, re.DOTALL)
    return {"pmid": pmid, "title": strip(t.group(1)) if t else "",
            "abstract": " ".join(parts), "journal": strip(j.group(1)) if j else "",
            "abstract_structured": bool([a for a, _ in secs if "Label=" in a])}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_johnson_sinclair.csv")
    ap.add_argument("--out", default="data/sources/abstracts.json")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus).fillna({"study_doi": ""})
    pairs = (df[df.study_doi != ""][["study_ref", "study_doi"]]
             .drop_duplicates().values.tolist())
    out, missing = {}, []
    for ref, doi in pairs:
        pmid = pmid_for(doi)
        time.sleep(0.4)
        if not pmid:
            missing.append((ref, doi, "no PMID"))
            print(f"  --  {ref:34s} no PMID for {doi}")
            continue
        rec = record(pmid)
        time.sleep(0.4)
        if not rec or not rec["abstract"]:
            missing.append((ref, doi, f"PMID {pmid}, no abstract"))
            print(f"  --  {ref:34s} PMID {pmid} but no abstract")
            continue
        rec["doi"] = doi
        rec["study_ref"] = ref
        out[doi] = rec
        print(f"  ok  {ref:34s} PMID {pmid}  abstract {len(rec['abstract'])} chars"
              f"{'  (structured)' if rec['abstract_structured'] else ''}")

    with open(args.out, "w") as fh:
        json.dump({"n": len(out), "records": out,
                   "missing": [{"study_ref": r, "doi": d, "why": w}
                               for r, d, w in missing]}, fh, indent=1)
    print(f"\n{len(out)} of {len(pairs)} studies have a title and abstract")
    if missing:
        print(f"{len(missing)} missing; these need manual retrieval:")
        for r, d, w in missing:
            print(f"  {r}  {d}  ({w})")
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()

"""Resolve the corpus's author-year references to DOIs from the review's own reference list.

The study rows name their sources as "Waziry et al. (2023)". An audit needs a stable identifier
instead, both to deduplicate against the second source review and so a reader can check any row.

The DOIs come from the same article the rows came from, which keeps the corpus rebuildable from
one URL. A reference that does not resolve is left empty rather than guessed: a wrong DOI silently
attributes someone else's reporting to the wrong paper, which is worse than a gap.
"""
import argparse
import html
import json
import re
import shutil
import ssl
import subprocess
import sys
import urllib.request

import pandas as pd

URL = ("https://www.frontiersin.org/journals/genetics/articles/"
       "10.3389/fgene.2026.1836446/full")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>,;]+)", re.IGNORECASE)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as fh:
            return fh.read().decode("utf-8", "replace"), "urllib"
    except (urllib.error.URLError, ssl.SSLError) as exc:
        reason = getattr(exc, "reason", exc)
        if shutil.which("curl") is None:
            sys.exit(f"urllib failed ({reason}) and curl is not installed")
        done = subprocess.run(["curl", "-sL", "--max-time", "90", "-A", UA, url],
                              capture_output=True, check=False)
        if done.returncode != 0 or not done.stdout:
            sys.exit(f"urllib failed ({reason}) and curl exited {done.returncode}")
        return done.stdout.decode("utf-8", "replace"), f"curl (urllib failed: {reason})"


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\xa0", " ")


def references(page):
    """Return (plain text, doi or None) for every reference-shaped block on the page."""
    out = []
    # Frontiers marks each reference with its own anchor; fall back to list items.
    blocks = re.findall(r'<div[^>]*class="[^"]*References?[^"]*"[^>]*>(.*?)</div>', page, re.DOTALL)
    if not blocks:
        blocks = re.findall(r"<li[^>]*>(.*?)</li>", page, re.DOTALL)
    for b in blocks:
        t = re.sub(r"\s+", " ", text(b)).strip()
        if len(t) < 40:
            continue
        m = DOI_RE.search(b) or DOI_RE.search(t)
        doi = m.group(1).rstrip(".)") if m else None
        out.append((t, doi))
    return out


def key(ref):
    """('waziry', '2023') from 'Waziry et al. (2023)' or 'Michels and Binder (2024)'."""
    m = re.match(r"([A-Za-z'\-]+)", ref)
    y = re.search(r"\((\d{4})\)", ref)
    return (m.group(1).lower() if m else ""), (y.group(1) if y else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_johnson_sinclair.csv")
    ap.add_argument("--out", default="data/corpus_johnson_sinclair.csv")
    ap.add_argument("--report", default="data/sources/doi_resolution.json")
    args = ap.parse_args()

    page, how = fetch(URL)
    print(f"fetched via {how}")
    refs = references(page)
    print(f"{len(refs)} reference-shaped blocks, {sum(1 for _, d in refs if d)} carrying a DOI")

    df = pd.read_csv(args.corpus)
    resolved, report = {}, []
    for ref in sorted(df.study_ref.unique()):
        surname, year = key(ref)
        hits = [(t, d) for t, d in refs
                if d and t.lower().startswith(surname) and year and year in t[:200]]
        if len(hits) == 1:
            resolved[ref] = hits[0][1]
            report.append({"study_ref": ref, "doi": hits[0][1], "status": "unique"})
        elif not hits:
            report.append({"study_ref": ref, "doi": None, "status": "no match"})
        else:
            uniq = {d for _, d in hits}
            if len(uniq) == 1:
                resolved[ref] = hits[0][1]
                report.append({"study_ref": ref, "doi": hits[0][1],
                               "status": f"{len(hits)} blocks, one DOI"})
            else:
                report.append({"study_ref": ref, "doi": None,
                               "status": f"ambiguous: {sorted(uniq)}"})

    df["study_doi"] = df.study_ref.map(resolved).fillna("")
    df.to_csv(args.out, index=False)
    with open(args.report, "w") as fh:
        json.dump({"source_url": URL, "resolution": report}, fh, indent=1)

    ok = sum(1 for r in report if r["doi"])
    print(f"\nresolved {ok} of {len(report)} studies")
    for r in report:
        if not r["doi"]:
            print(f"  UNRESOLVED  {r['study_ref']}: {r['status']}")
    print(f"\n{args.out} updated; audit trail in {args.report}")


if __name__ == "__main__":
    main()

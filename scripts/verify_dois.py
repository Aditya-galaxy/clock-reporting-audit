"""Check every resolved DOI against Crossref: does it name that first author and that year?

The resolver matched references by surname prefix and year inside one page, and it reported 41 of
41. A perfect hit rate from a loose matcher is a reason to check it, not to trust it. Common
surnames (Li, Corley, Lee) and three different Corley papers are exactly where a prefix match
goes wrong, and a wrong DOI attributes one group's reporting to another.

Crossref is independent of the review, so agreement means two sources agree rather than one source
repeated. A mismatch is printed and the DOI is cleared.
"""
import argparse
import json
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import pandas as pd

UA = "clock-reporting-audit/0.1 (research; contact via repository)"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA,
                                               "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as fh:
            return json.loads(fh.read().decode("utf-8", "replace"))
    except (urllib.error.URLError, ssl.SSLError):
        if shutil.which("curl") is None:
            return None
        done = subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA,
                               "-H", "Accept: application/json", url],
                              capture_output=True, check=False)
        if done.returncode != 0 or not done.stdout:
            return None
        try:
            return json.loads(done.stdout.decode("utf-8", "replace"))
        except json.JSONDecodeError:
            return None


def expected(ref):
    m = re.match(r"([A-Za-z'\-]+)", ref)
    y = re.search(r"\((\d{4})\)", ref)
    return (m.group(1).lower() if m else ""), int(y.group(1)) if y else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--corpus", default="data/corpus_johnson_sinclair.csv")
    ap.add_argument("--out", default="data/sources/doi_verification.json")
    ap.add_argument("--write", action="store_true",
                    help="clear DOIs that fail verification")
    args = ap.parse_args()

    df = pd.read_csv(args.corpus).fillna({"study_doi": ""})
    pairs = (df[df.study_doi != ""][["study_ref", "study_doi"]]
             .drop_duplicates().values.tolist())
    print(f"verifying {len(pairs)} DOIs against Crossref\n")

    report, bad = [], set()
    for ref, doi in pairs:
        surname, year = expected(ref)
        data = get("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe=""))
        time.sleep(0.2)
        if not data or "message" not in data:
            report.append({"study_ref": ref, "doi": doi, "status": "crossref unreachable"})
            print(f"  ?  {ref:34s} {doi}  (no Crossref answer)")
            continue
        msg = data["message"]
        authors = msg.get("author") or []
        first = (authors[0].get("family", "") if authors else "").lower()
        parts = (msg.get("published") or msg.get("issued") or {}).get("date-parts") or [[None]]
        got_year = parts[0][0]
        title = (msg.get("title") or [""])[0]
        a_ok = bool(first) and first.startswith(surname[:5])
        y_ok = got_year is not None and year is not None and abs(got_year - year) <= 1
        status = "ok" if (a_ok and y_ok) else "MISMATCH"
        if status == "MISMATCH":
            bad.add(doi)
        report.append({"study_ref": ref, "doi": doi, "status": status,
                       "crossref_first_author": first, "crossref_year": got_year,
                       "crossref_title": title,
                       "author_ok": a_ok, "year_ok": y_ok})
        flag = "ok" if status == "ok" else "!!"
        print(f"  {flag} {ref:34s} {first or '-'} {got_year}  {title[:62]}")

    with open(args.out, "w") as fh:
        json.dump({"n_checked": len(pairs), "n_mismatch": len(bad),
                   "verification": report}, fh, indent=1)
    print(f"\n{len(pairs) - len(bad)} of {len(pairs)} agree with Crossref")
    if bad:
        print(f"{len(bad)} mismatched: {sorted(bad)}")
        if args.write:
            df.loc[df.study_doi.isin(bad), "study_doi"] = ""
            df.to_csv(args.corpus, index=False)
            print("mismatched DOIs cleared from the corpus")
        else:
            print("rerun with --write to clear them")
        sys.exit(1)


if __name__ == "__main__":
    main()

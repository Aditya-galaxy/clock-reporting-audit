"""Fetch and parse the four study tables from Johnson and Sinclair (Front Genet 2026).

The article is open access and its tables are in the served HTML, so the corpus is rebuildable
from the DOI by anyone, with no browser and no manual transcription. That matters more than
convenience: an audit of other people's reporting has to be reproducible from its own sources.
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

URL = ("https://www.frontiersin.org/journals/genetics/articles/"
       "10.3389/fgene.2026.1836446/full")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")


def fetch(url):
    """Fetch the article, tolerating a TLS-intercepting proxy.

    Python ships its own CA bundle, which will not contain a corporate interception CA even when
    the system store does. curl uses the system store, so where urllib fails on certificate
    verification curl usually succeeds. Trying both, and saying which worked, beats telling a
    reader to disable verification.
    """
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as fh:
            return fh.read().decode("utf-8", "replace"), "urllib"
    except (urllib.error.URLError, ssl.SSLError) as exc:
        reason = getattr(exc, "reason", exc)
        if shutil.which("curl") is None:
            sys.exit(f"urllib failed ({reason}) and curl is not installed")
        done = subprocess.run(
            ["curl", "-sL", "--max-time", "90", "-A", UA, url],
            capture_output=True, check=False)
        if done.returncode != 0 or not done.stdout:
            sys.exit(f"urllib failed ({reason}) and curl exited {done.returncode}")
        return done.stdout.decode("utf-8", "replace"), f"curl (urllib failed: {reason})"


def cells(row):
    return [html.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip()
            for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.DOTALL)]


def parse(page):
    out = []
    for ti, table in enumerate(re.findall(r"<table.*?</table>", page, re.DOTALL)):
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table, re.DOTALL)
        if not rows:
            continue
        header = cells(rows[0])
        for row in rows[1:]:
            c = cells(row)
            if len(c) < 3:
                continue
            rec = {"table": ti}
            rec.update({h: (c[i] if i < len(c) else "") for i, h in enumerate(header)})
            out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="data/sources/johnson_sinclair_tables.json")
    args = ap.parse_args()
    page, how = fetch(URL)
    print(f"fetched via {how}")
    rows = parse(page)
    if not rows:
        sys.exit("no table rows parsed; the article layout may have changed")
    with open(args.out, "w") as fh:
        json.dump({"source_url": URL, "doi": "10.3389/fgene.2026.1836446",
                   "n_rows": len(rows), "rows": rows}, fh, indent=1)
    print(f"{len(rows)} table rows written to {args.out}")


if __name__ == "__main__":
    main()

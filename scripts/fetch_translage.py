"""Fetch the TranslAGE supplementary tables, the audit's second source corpus.

Sehgal et al., Nature Medicine 2026 (PMID 42629466, doi 10.1038/s41591-026-04562-9,
PMC13577923) catalogue longevity intervention studies and the epigenetic biomarkers each one
reports. Supplementary Table 4, "Individual intervention x biomarker responses", is the same
shape as this audit's corpus: one row per study and biomarker with whether it moved.

Adding it addresses the single-source limitation declared in the protocol. It also widens the
clock denominator, because Johnson and Sinclair tabulate next-generation clocks only while
TranslAGE catalogues biomarkers generally.

Downloaded files are untrusted input. They land in their own directory, are never executed, and
are parsed by path rather than by anything the archive names itself.
"""
import argparse
import hashlib
import json
import os
import shutil
import ssl
import subprocess
import sys
import urllib.request

PMC = "13577923"
DOI = "10.1038/s41591-026-04562-9"
# Fetched from the publisher's static host rather than from PMC. PMC serves these files behind a
# JavaScript cookie challenge ("Preparing to download..."), which a script cannot pass and which
# a script should not try to pass. Springer serves the same open-access files directly.
BASE = ("https://static-content.springer.com/esm/"
        "art%3A10.1038%2Fs41591-026-04562-9/MediaObjects")
UA = "clock-reporting-audit/0.1 (research; contact via repository)"
# Only the two tables this audit needs. The rest of the twenty are left alone.
WANTED = {
    "41591_2026_4562_MOESM4_ESM.xlsx": "supp_table_01_datasets_and_biomarker_catalog.xlsx",
    "41591_2026_4562_MOESM7_ESM.xlsx": "supp_table_04_intervention_by_biomarker_responses.xlsx",
}


def fetch(url, dest):
    """Download to dest, tolerating a TLS-intercepting proxy as the other fetchers do."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=180) as fh:
            data = fh.read()
        how = "urllib"
    except (urllib.error.URLError, ssl.SSLError) as exc:
        reason = getattr(exc, "reason", exc)
        if shutil.which("curl") is None:
            sys.exit(f"urllib failed ({reason}) and curl is not installed")
        done = subprocess.run(["curl", "-sL", "--max-time", "180", "-A", UA, url],
                              capture_output=True, check=False)
        if done.returncode != 0 or not done.stdout:
            sys.exit(f"urllib failed ({reason}) and curl exited {done.returncode}")
        data, how = done.stdout, f"curl (urllib failed: {reason})"
    # An xlsx is a zip; anything else means the server returned a page, not the file.
    if not data.startswith(b"PK"):
        sys.exit(f"{url} did not return a workbook (first bytes {data[:16]!r})")
    with open(dest, "wb") as fh:
        fh.write(data)
    return how, len(data), hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out-dir", default="data/sources/translage")
    ap.add_argument("--report", default="data/sources/translage/provenance.json")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    files = []
    for remote, local in WANTED.items():
        dest = os.path.join(args.out_dir, local)
        how, n, digest = fetch(f"{BASE}/{remote}", dest)
        print(f"  {local}  {n/1024:.0f} KB via {how}")
        files.append({"remote": remote, "local": local, "bytes": n, "sha256": digest})

    with open(args.report, "w") as fh:
        json.dump({"source": "Sehgal et al., Nature Medicine 2026",
                   "pmid": "42629466", "pmc": f"PMC{PMC}",
                   "doi": DOI,
                   "note": ("fetched from the publisher static host; PMC serves these behind a "
                            "JavaScript cookie challenge"),
                   "base_url": BASE, "files": files}, fh, indent=2)
    print(f"\nwritten {len(files)} files and {args.report}")


if __name__ == "__main__":
    main()

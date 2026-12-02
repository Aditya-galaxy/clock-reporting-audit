"""Parse the TranslAGE supplementary tables into this audit's row schema.

TranslAGE differs from the first source in a way that matters more than its size. Johnson and
Sinclair tabulate what each paper *reported*. TranslAGE states that it "calculate[s] a consistent
set of 16 prominent epigenetic clocks for each study", so its results are an independent, uniform
re-analysis that does not depend on what any paper chose to say.

That turns the audit's design into the classical outcome-reporting-bias design. Chan et al. (2004)
compared protocols against publications: what was measured against what was reported. Here the
uniform re-computation plays the role of the protocol, and the paper's title and abstract remain
the publication. Every study has all 16 clocks computed, so the denominator is complete and the
"floor" caveat that applies to the first corpus does not apply to this one.

Supplementary Table 4 is an intervention-by-biomarker matrix whose cells hold an effect size when
the biomarker responded and the literal "N.S." when it did not. Supplementary Table 1 carries the
publication link and the registered study design for each intervention.

One intervention is one arm, not one study: several arms share a publication, which is the same
arm structure the first corpus needed.
"""
import argparse
import json
import re
import ssl
import subprocess
import sys
import urllib.request

import openpyxl
import pandas as pd

UA = "clock-reporting-audit/0.1 (research; contact via repository)"
T1 = "data/sources/translage/supp_table_01_datasets_and_biomarker_catalog.xlsx"
T4 = "data/sources/translage/supp_table_04_intervention_by_biomarker_responses.xlsx"

# TranslAGE's biomarker names mapped onto this audit's codebook names. Horvath2 is the skin and
# blood clock, which the codebook already distinguishes from the multi-tissue Horvath clock;
# conflating them would merge two different clocks into one row.
CLOCK_MAP = {
    "Horvath1": "Horvath", "Horvath2": "SkinBlood", "Hannum": "Hannum",
    "PCHorvath1": "PCHorvath", "PCHorvath2": "PCSkinBlood", "PCHannum": "PCHannum",
    "DNAEMRAge": "DNAmEMRAge", "OMICmAge": "OMICmAge", "PhenoAge": "PhenoAge",
    "GrimAgeV1": "GrimAge", "GrimAgeV2": "GrimAgeV2", "PCPhenoAge": "PCPhenoAge",
    "PCGrimAge": "PCGrimAge", "SystemsAge": "SystemsAge",
    "DunedinPoAm38": "DunedinPoAm", "DunedinPACE": "DunedinPACE",
}
GENERATION = {
    "Horvath": "gen1", "SkinBlood": "gen1", "Hannum": "gen1", "PCHorvath": "gen1",
    "PCSkinBlood": "gen1", "PCHannum": "gen1", "PhenoAge": "gen2", "GrimAge": "gen2",
    "GrimAgeV2": "gen2", "PCPhenoAge": "gen2", "PCGrimAge": "gen2", "SystemsAge": "gen2",
    "OMICmAge": "gen2", "DNAmEMRAge": "gen2", "DunedinPACE": "pace", "DunedinPoAm": "pace",
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as fh:
            return fh.read().decode("utf-8", "replace")
    except (urllib.error.URLError, ssl.SSLError):
        done = subprocess.run(["curl", "-sL", "--max-time", "60", "-A", UA, url],
                              capture_output=True, check=False)
        return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""


def resolve_pmids(links):
    """Publication link to PMID, as strings throughout.

    The NCBI converter returns pmid as a JSON number. Comparing that against PMIDs held as
    strings silently fails for every record, which is how an earlier pass reported four overlaps
    where there are more. Everything is coerced to str at the boundary.
    """
    out = {}
    pmcs = sorted({m.group(0) for L in links if (m := re.search(r"PMC\d+", L))})
    conv = {}
    if pmcs:
        try:
            data = json.loads(get("https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/"
                                  "?format=json&ids=" + ",".join(pmcs)))
            for rec in data.get("records", []):
                if rec.get("pmcid") and rec.get("pmid") is not None:
                    conv[str(rec["pmcid"])] = str(rec["pmid"])
        except json.JSONDecodeError:
            pass
    for L in links:
        m = re.search(r"PMC\d+", L)
        if m:
            out[L] = conv.get(m.group(0))
            continue
        m2 = re.search(r"(?:pubmed\.ncbi\.nlm\.nih\.gov/|/)(\d{7,8})", L)
        out[L] = str(m2.group(1)) if m2 else None
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--existing", default="data/corpus_coded.csv")
    ap.add_argument("--out", default="data/corpus_translage.csv")
    ap.add_argument("--report", default="results/translage_merge.json")
    args = ap.parse_args()

    # Supplementary Table 1: catalogue, one row per intervention.
    cat_rows = [r for r in openpyxl.load_workbook(T1)["Effect Sizes"]
                .iter_rows(values_only=True) if r[0]]
    chdr = [str(c) if c else "" for c in cat_rows[0]]
    col = {name: chdr.index(name) for name in chdr if name}
    link_i = next(i for i, c in enumerate(chdr) if "main publication" in c)
    cat = {}
    for r in cat_rows[1:]:
        cat[str(r[0])] = {
            "link": str(r[link_i] or "").strip(),
            "n": r[col.get("Total subjects", -1)] if "Total subjects" in col else None,
            "days": r[col.get("Length of intervention (Days)", -1)]
            if "Length of intervention (Days)" in col else None,
            "allocation": str(r[col["Study Design: Allocation"]] or "")
            if "Study Design: Allocation" in col else "",
            "category": str(r[col["Intervention Category"]] or "")
            if "Intervention Category" in col else "",
        }

    pmids = resolve_pmids({v["link"] for v in cat.values()})

    # Supplementary Table 4: intervention x biomarker, effect size or "N.S."
    m_rows = list(openpyxl.load_workbook(T4)["Sheet1"].iter_rows(values_only=True))
    biomarkers = [str(c) for c in m_rows[0][1:]]
    unmapped = [b for b in biomarkers if b not in CLOCK_MAP]
    if unmapped:
        sys.exit(f"unmapped biomarker columns: {unmapped}")

    rows = []
    for r in m_rows[1:]:
        arm = str(r[0])
        info = cat.get(arm, {})
        pmid = pmids.get(info.get("link", ""))
        for b, cell in zip(biomarkers, r[1:], strict=True):
            raw = "" if cell is None else str(cell).strip()
            if raw.upper() in {"N.S.", "NS", "N.S"}:
                sig, direction, eff = "no", "none", None
            else:
                try:
                    eff = float(raw)
                except ValueError:
                    continue                      # blank or unusable cell, not a result
                sig = "yes"
                direction = "decrease" if eff < 0 else "increase"
            clock = CLOCK_MAP[b]
            rows.append({
                "source_review": "translage_2026", "study_ref": arm,
                "arm_key": arm, "intervention": arm,
                "duration": info.get("days"), "n_analysed": info.get("n"),
                "clock": clock, "clock_generation": GENERATION.get(clock, "other"),
                "direction": direction, "significant": sig, "effect_size": eff,
                "pmid": pmid or "", "publication_link": info.get("link", ""),
                "allocation": info.get("allocation", ""),
                "intervention_category": info.get("category", ""),
                "source_location": "Sehgal et al. 2026, Supplementary Table 4",
            })

    df = pd.DataFrame(rows)
    df.to_csv(args.out, index=False)

    existing = pd.read_csv(args.existing)
    mine = {str(int(x)) for x in existing.pmid.dropna().unique()}
    have = df[df.pmid != ""]
    overlap = sorted(set(have.pmid) & mine)
    new = sorted(set(have.pmid) - mine)
    nolink = sorted(df[df.pmid == ""].study_ref.unique())

    print(f"{len(df)} rows, {df.study_ref.nunique()} arms, {df.clock.nunique()} clocks")
    print(f"significant {int((df.significant == 'yes').sum())} of {len(df)} "
          f"({(df.significant == 'yes').mean():.0%})\n")
    print(f"publications already in the corpus: {len(overlap)}")
    print(f"publications new to the corpus:     {len(new)}")
    print(f"arms with no publication link:      {len(nolink)} "
          f"(private datasets; cannot be coded for prominence)")
    print("\nclocks, and how often each responded:")
    g = df.groupby("clock").agg(measured=("clock", "size"),
                                moved=("significant", lambda s: (s == "yes").sum()))
    g["rate"] = (g.moved / g.measured).map("{:.0%}".format)
    print(g.sort_values("moved", ascending=False).to_string())

    with open(args.report, "w") as fh:
        json.dump({"n_rows": len(df), "n_arms": int(df.study_ref.nunique()),
                   "n_clocks": int(df.clock.nunique()),
                   "overlapping_pmids": overlap, "new_pmids": new,
                   "arms_without_publication": nolink,
                   "clock_response_rates": {k: {"measured": int(v.measured),
                                                "moved": int(v.moved)}
                                            for k, v in g.iterrows()}}, fh, indent=2)
    print(f"\nwritten {args.out} and {args.report}")


if __name__ == "__main__":
    main()

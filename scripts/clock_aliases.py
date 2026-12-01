"""One alias table for clock names as they appear in running prose.

Separate from the table-cell patterns in parse_johnson_sinclair.py on purpose. A table cell reads
"GrimAge: down"; an abstract reads "DNAm GrimAge acceleration" or "the Horvath multi-tissue
clock". The two need different patterns and sharing one would quietly break both.

Matching is longest-pattern-first with the matched span masked out, so "PC GrimAge" cannot also
count as "GrimAge", and "GrimAge2" cannot count as "GrimAge". That ordering bug is easy to make
and it inflates the measured-clock count, which is the audit's denominator.

First-generation clocks are included even though the source review tabulates only
next-generation ones. That is deliberate: a Horvath mention in an abstract is evidence the study
measured Horvath, which partially recovers the denominator the review's scope hides.
"""
import re

# name -> (regex, generation). Order of this dict is not the match order; see ORDER.
CLOCKS = {
    # next generation, PC and v2 variants first
    "PCPhenoAge":  (r"(?:PC|principal[- ]component)[\s\-]*(?:DNAm\s*)?PhenoAge", "gen2"),
    "PCGrimAge":   (r"(?:PC|principal[- ]component)[\s\-]*(?:DNAm\s*)?GrimAge", "gen2"),
    "PCHorvath":   (r"(?:PC|principal[- ]component)[\s\-]*Horvath", "gen1"),
    "PCHannum":    (r"(?:PC|principal[- ]component)[\s\-]*Hannum", "gen1"),
    "GrimAgeV2":   (r"GrimAge[\s\-]*(?:V|version\s*)?2\b", "gen2"),
    "PhenoAge":    (r"(?:DNAm\s*)?PhenoAge|Levine(?:'s)?\s+clock", "gen2"),
    "GrimAge":     (r"(?:DNAm\s*)?GrimAge", "gen2"),
    "DunedinPACE": (r"Dunedin\s*PACE|DunedinPACE", "pace"),
    "DunedinPoAm": (r"Dunedin\s*PoAm(?:38)?", "pace"),
    "SystemsAge":  (r"Systems?[\s\-]*Age", "gen2"),
    "OMICmAge":    (r"OMICm\s*Age", "gen2"),
    "InflammAge":  (r"Inflamm\s*Age", "gen2"),
    "CausAge":     (r"Caus\s*Age", "other"),
    "DamAge":      (r"Dam\s*Age", "other"),
    "AdaptAge":    (r"Adapt\s*Age", "other"),
    "FitAge":      (r"Fit\s*Age", "other"),
    "IntrinsicAge": (r"intrinsic\s+epigenetic\s+age\s+acceleration|\bIEAA\b", "gen1"),
    "ExtrinsicAge": (r"extrinsic\s+epigenetic\s+age\s+acceleration|\bEEAA\b", "gen1"),
    # first generation
    "SkinBlood":   (r"skin[\s\-]*(?:and|&)?[\s\-]*blood\s*(?:clock)?|Horvath\s*2", "gen1"),
    "Horvath":     ((r"Horvath(?:'s)?(?:\s+(?:multi[\s\-]*tissue|pan[\s\-]*tissue))?"
                     r"(?:\s+clock)?|\bHorvath\b"), "gen1"),
    "Hannum":      (r"Hannum(?:'s)?(?:\s+clock)?", "gen1"),
    "Zhang":       (r"Zhang(?:'s)?\s+(?:clock|elastic\s*net|BLUP)", "gen1"),
    "Lin":         (r"\bLin(?:'s)?\s+clock", "gen1"),
    "Weidner":     (r"Weidner(?:'s)?\s+(?:clock|3[\s\-]CpG)", "gen1"),
    "VidalBralo":  (r"Vidal[\s\-]*Bralo", "gen1"),
    "Telomere":    (r"DNAm\s*TL|telomere\s+length\s+clock|DNAmTL", "other"),
    "EpiToc":      (r"epiTOC2?|\bepiTOC\b", "other"),
    "MiAge":       (r"\bMiAge\b", "other"),
    "Retroage":    (r"\bRetroAge\b", "other"),
    "StocZ":       (r"\bStoc[ZPH]\b|stochastic\s+clock", "other"),
    "Bohlin":      (r"Bohlin", "gen1"),
    "Knight":      (r"Knight(?:'s)?\s+(?:gestational|clock)", "gen1"),
}

# Longest / most specific first. Masking means an earlier match removes that text, so a generic
# pattern can never steal a span a specific one already claimed.
ORDER = ["PCPhenoAge", "PCGrimAge", "PCHorvath", "PCHannum", "GrimAgeV2",
         "DunedinPACE", "DunedinPoAm", "SkinBlood", "IntrinsicAge", "ExtrinsicAge",
         "PhenoAge", "GrimAge", "SystemsAge", "OMICmAge", "InflammAge",
         "CausAge", "DamAge", "AdaptAge", "FitAge",
         "Horvath", "Hannum", "Zhang", "Lin", "Weidner", "VidalBralo",
         "Telomere", "EpiToc", "MiAge", "Retroage", "StocZ", "Bohlin", "Knight"]

if set(ORDER) != set(CLOCKS):
    # A clock in one and not the other is silently skipped or crashes at match time.
    # Fail at import, where the cause is obvious.
    raise RuntimeError(f"ORDER and CLOCKS disagree: {sorted(set(ORDER) ^ set(CLOCKS))}")

# A generic mention is not a clock. Tracked separately: a study whose abstract says only
# "epigenetic age decreased" has named no clock, which is itself a reporting fact.
GENERIC = re.compile(
    r"epigenetic\s+(?:age|aging|clock)|DNA\s*methylation\s+age|DNAm\s+age|biological\s+age|"
    r"methylation[\s\-]*based\s+age|pace\s+of\s+aging|age\s+acceleration", re.IGNORECASE)


def find(text):
    """Return {clock: [(start, end), ...]} for every clock named in text, spans unmasked."""
    if not text:
        return {}
    work = text
    hits = {}
    for name in ORDER:
        pattern = CLOCKS[name][0]
        spans = []
        while True:
            m = re.search(pattern, work, re.IGNORECASE)
            if not m:
                break
            spans.append((m.start(), m.end()))
            # Mask with a same-length filler so later spans stay comparable to the original text.
            work = work[:m.start()] + ("\x00" * (m.end() - m.start())) + work[m.end():]
        if spans:
            hits[name] = spans
    return hits


def sentences(text):
    """Split on sentence ends, keeping structured-abstract labels as their own boundary."""
    if not text:
        return []
    t = re.sub(r"(\b[A-Z][A-Za-z ]{2,24}):\s", r"|||\1: ", text)
    parts = re.split(r"(?<=[.!?])\s+|\|\|\|", t)
    return [p.strip() for p in parts if p.strip()]

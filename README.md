# Which clock gets reported?

**A reporting audit of epigenetic ageing intervention studies. Protocol written and analysis code
frozen before any study was extracted.**

When a trial measures five epigenetic clocks and reports that an intervention slowed ageing, how
many clocks did it measure, how many reached the abstract, and does a clock's chance of reaching
the abstract depend on whether it moved?

## Why

The three best-powered trials disagree about which clock responds, and two of them are exactly
inverted:

| Trial | Responded | Null |
|---|---|---|
| CALERIE (n=220, 2 y) | DunedinPACE | PCPhenoAge, PCGrimAge |
| COSMOS (n=958, 2 y) | PCPhenoAge, PCGrimAge | DunedinPACE |
| MACRO (n=148, 1 y) | none | all; clocks moved the wrong way, mediation null |

Borrus et al. (*Aging Cell* 2026) write that "many recent studies still report a single positive
chronological clock while ignoring null results from mortality or pace-of-aging clocks", and show
case examples. Nobody has put a number on it. In five of six datasets they re-analysed, exactly
one clock was significant, and four of those five lost significance under correction.

If a clock's chance of being reported depends on its result, part of that between-trial
disagreement lives in the literature rather than in the biology, and the meta-analyses now being
built to qualify clocks as trial surrogate endpoints inherit the bias.

## What this is not

Not a claim that any paper is misleading, and no paper is characterised as such. Reporting fewer
clocks than were measured is ordinary scientific writing. The question is whether the selection is
**associated with the result**, which is a property of a corpus, not of an author.

Not biology. It cannot say which clock is right.

## Design

- **Corpus**: the union of two already-published curated lists, TranslAGE (51 studies, Sehgal et
  al. *Nat Med* 2026) and Johnson & Sinclair (41 studies, *Front Genet* 2026), so the sample is
  defined by someone else.
- **Unit**: one row per study x clock, including clocks measured but never reported.
- **Blinding**: prominence coded in a separate pass from significance.
- **Reliability**: 20% double-coded, Cohen's kappa reported, recode if below 0.8.
- **Primary estimand**: the odds ratio on `significant` in a model of whether a clock reaches the
  title or abstract. **No result-dependent reporting gives an odds ratio of 1.**

Full protocol in `protocol/PROTOCOL.md`, including the conditions under which this comes out null
and the limits, both written in advance.

## Status

Protocol frozen. Extraction not started.

`data/SYNTHETIC_smoke_test.csv` contains **fabricated rows** used only to prove the pipeline runs.
Every row carries `coder = SYNTHETIC`, `source_location = SYNTHETIC`, and a `10.0000/FAKE.*` DOI.
It is not data and no number in it means anything.

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/validate_extraction.py data/SYNTHETIC_smoke_test.csv
.venv/bin/python scripts/analyse.py data/SYNTHETIC_smoke_test.csv
```

The analysis script was written before extraction and is not to be edited after real rows exist.
If it has to change, the change and its reason go in the commit history where a reader can see
them.

## Findings so far

The pre-registered primary analysis is complete for the title and abstract tier:
a clock result reaches a paper's title or abstract 77% of the time when significant and
32% of the time when null (OR 6.35 [2.76, 14.63], p = 1.4e-5). Conditioning on the arm, which
removes every between-paper difference, the effect holds (exact permutation p = 1.5e-6). Full
write-up, including what would overturn it, in [results/FINDINGS.md](results/FINDINGS.md).

The finer prominence tiers still need the full papers.

`scripts/verify_all.py` recomputes every headline number independently of the code that
produced it: the odds ratio from the raw cells and by a hand-rolled logit, the within-arm
expectation from the hypergeometric mean, and the permutation p by full enumeration.

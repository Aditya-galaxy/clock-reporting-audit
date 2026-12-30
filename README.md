# Which clock gets reported?

**A meta-epidemiological study of selective outcome reporting in epigenetic ageing intervention
trials. The protocol and analysis code were written and committed before any study was extracted.**

When a trial measures five epigenetic clocks and reports that an intervention slowed ageing, how
many clocks did it measure, how many reached the abstract, and does a clock's chance of reaching
the abstract depend on whether it moved?

## Status, and what to distrust

**Complete:** the pre-specified primary analysis, on 41 studies, and a second corpus of 20
publications. Seven publications are in both, so the two cover 54 in all and are not independent. **Not complete:** the prominence tiers below the abstract, which need all the full
papers read.

Read these before the results.

- **The protocol was not registered.** It was committed to git on 1 December 2026, before extraction
  started the same day, but this repository went on GitHub on 2 December, with the results. The
  order rests on the commit history, not on a registry or a public timestamp.

- **Coding is by one person, and the reliability check is weaker than a kappa of 1.00 suggests.**
  30 of the 136 unique study-by-clock pairs (22%, described earlier as a random 20%) were
  double-coded, giving kappa 1.00 for prominence. Three things qualify that. The same person wrote
  the matcher and the hand codes, so it is regex-against-reader rather than inter-rater
  reliability. The protocol asked for kappa on `prominence` and `significant`; `significant` comes
  from the source review's tables rather than from any reading here, so that half of the
  requirement cannot be discharged by this design at all, and the second figure reported was for
  the result-sentence flag instead. And in those 30 rows the result-sentence flag is perfectly
  collinear with prominence (13 abstract and true, 17 pending and false, no exceptions), while the
  full corpus holds 9 rows named in an abstract without a result-stating sentence and 4 title rows,
  none of them sampled. So the second kappa contains no case that could discriminate the variable,
  and sensitivity definition B rests on a flag validated by nothing. An independent coder, and a
  sample stratified to include those 13 rows, would both be worth more.
- **The prominence coding is mechanical, and that is the point.** Every code is re-derivable from
  PubMed by `reproduce.sh`. Disagree with a call and you can find it, change the rule and re-run
  the whole analysis. That is offered in place of trust.
- **The second corpus is a lower bound, not a replication, and mostly not a second sample.** Two
  separate reasons. First, TranslAGE's denominator counts clocks it could compute from the data,
  most of which the original authors never ran, and a paper cannot selectively report a clock it
  never computed, so its weaker estimate is expected rather than contradictory. Second, and more
  decisive, only five of its 20 publications carry within-publication information and **four of
  those five are already in corpus 1**; the single new informative paper points the other way. It
  is a measurement check on the original sample, not confirmation from a new one.
- **Emphasis is not intent.** Reporting the clock that moved is ordinary scientific communication.
  Nothing here is a claim about any author's conduct, and the finding is about what the literature
  looks like in aggregate.
- **The first corpus's measured-clock count is a floor**, because its source review tabulates
  next-generation clocks only. This biases the primary estimate toward the null.

Known errors found and corrected during the work are listed in
[results/FINDINGS.md](results/FINDINGS.md), including one that moved the primary estimate against
this study's own hypothesis.

## Licence and sources

Code is MIT, the writing and derived data are CC BY 4.0, and both source corpora are
redistributed under their own CC BY 4.0 licences with attribution. See [LICENSE](LICENSE), which
names what came from where.

| Source | Licence |
|---|---|
| Johnson and Sinclair, *Front Genet* 2026, doi 10.3389/fgene.2026.1836446 | CC BY 4.0 |
| Sehgal et al., *Nat Med* 2026, doi 10.1038/s41591-026-04562-9 | CC BY 4.0 |

## Design and terminology

**Design.** Meta-epidemiological study: the unit of analysis is a published study, and the
outcome is a property of how that study reported, not of the intervention it tested.

**Phenomenon.** The target is **selective outcome reporting**, also called outcome reporting bias
(ORB): the published account of a study emphasises outcomes according to their results. The
canonical demonstration is Chan et al. (JAMA 2004), who compared trial protocols against the
resulting publications; the standard assessment framework is ORBIT (Kirkham et al., BMJ 2018).

**Where this study differs from classical ORB work.** Chan and ORBIT compare a protocol or
registry entry against the publication, and so can detect an outcome that was measured and never
reported at all. This study has no protocols. It compares the set of clocks a source review
records as *measured* against the subset a paper names in its *title or abstract*, so it measures
differential prominence among reported outcomes rather than outright omission. That is a weaker
contrast and it is stated here rather than discovered in review.

| Term used here | Standard term | Definition in this study |
|---|---|---|
| `prominence` | reporting prominence | highest location a clock result reaches in its paper |
| `prominent` | — | reached the title or abstract (the pre-specified primary dichotomy) |
| `significant` | — | as the source paper defines it, not re-tested here |
| arm | independent comparison | a study may contribute more than one |
| `dataset_shared` | participant overlap | two reports drawing on the same participants |
| within-arm test | conditional (stratified) analysis | between-study confounding cannot contribute |
| height, type 2 diabetes | negative control outcome | in the companion MR repository |

**Estimand.** The odds ratio for a clock result reaching the title or abstract, significant
versus null, conditional on the study. A literature with no result-dependent reporting gives 1.

**Reporting standards.** Corpus construction follows PRISMA 2020 in structure (sources, eligibility,
flow, and reasons for exclusion are recorded in `data/sources/`), with the deviation that the
sampling frame is a published review's tables rather than a database search. Deviations from the
protocol are listed in `results/FINDINGS.md` rather than silently absorbed.

## Key references

| | |
|---|---|
| Chan et al. 2004, *JAMA*, selective outcome reporting | PMID 15161896, doi 10.1001/jama.291.20.2457 |
| Kirkham et al. 2018, *BMJ*, ORB assessment (ORBIT) | PMID 30266736, doi 10.1136/bmj.k3802 |
| Johnson and Sinclair 2026, *Front Genet*, the sampling frame | doi 10.3389/fgene.2026.1836446 |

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

## Checking that the pipeline runs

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

The pre-specified primary analysis is complete for the title and abstract tier:
a clock result reaches a paper's title or abstract 77% of the time when significant and
32% of the time when null (OR 6.35 [2.76, 14.63], p = 1.4e-5). Conditioning on the arm, which
removes every between-paper difference, the effect holds (exact permutation p = 1.5e-6). Full
write-up, including what would overturn it, in [results/FINDINGS.md](results/FINDINGS.md).

The finer prominence tiers still need the full papers.

`scripts/verify_all.py` recomputes every headline number independently of the code that
produced it: the odds ratio from the raw cells and by a hand-rolled logit, the within-arm
expectation from the hypergeometric mean, and the permutation p by full enumeration.

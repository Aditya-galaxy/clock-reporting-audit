# Which clock gets reported?

**A meta-epidemiological study of selective outcome reporting in epigenetic ageing intervention
trials. Pre-registered protocol, written before any data extraction.**

> **Correction, 30 December 2026.** Two errors in the text below are left in place rather than
> edited, because this file is the pre-extraction artifact and rewriting it would destroy the only
> evidence for the ordering it is meant to establish.
> 1. "Pre-registered" is wrong. The protocol was committed to git on 1 December 2026 before
>    extraction began, but it was never lodged with a registry. "Pre-specified" is what is true,
>    and that is the wording used in the README and FINDINGS.
> 2. The ORBIT citation below gives *BMJ* 2019. PMID 30266736 is *BMJ* 2018;362:k3802. The README
>    has the correct year.
>
> One substantive edit was made to this file after the first results existed, at commit `7b4944a`
> on 1 December at 16:59, which is 50 minutes after the first odds ratio was written to disk. It
> added the design label, the ORB framing, and a paragraph noting that this is the weaker of the
> two contrasts. No outcome, model, covariate, subgroup or threshold was changed; `git diff
> 0893058 e180fc7 -- scripts/analyse.py` shows the analysis script is lint-only different from the
> pre-extraction commit. The estimand statement and the PRISMA reference added in that same commit
> went into the README, not here, and were therefore also written after the primary result was
> known.

**Design.** Meta-epidemiological study. The unit of analysis is a published study; the outcome is
a property of its reporting, not of the intervention it tested.

**Phenomenon under study.** Selective outcome reporting, also called outcome reporting bias
(ORB). Canonical demonstration: Chan et al., JAMA 2004 (PMID 15161896). Standard assessment
framework: ORBIT, Kirkham et al., BMJ 2019 (PMID 30266736).

**Relation to classical ORB methodology.** ORBIT compares a registry entry or protocol against
the publication and can therefore detect an outcome measured and never reported. This study has
no protocols; it compares clocks recorded as measured by a source review against those a paper
names in its title or abstract. It therefore estimates differential prominence among reported
outcomes, not outright omission. This is the weaker of the two contrasts and is declared here
rather than discovered at review.

## The question

When a study measures several epigenetic clocks and reports that an intervention slowed ageing,
how many clocks did it measure, how many did it report prominently, and does the chance of a clock
reaching the abstract depend on whether it moved?

## Why it is worth asking

Three facts motivate it, all published.

1. **Clocks disagree about which interventions work.** CALERIE found an effect on DunedinPACE and
   not on PCPhenoAge or PCGrimAge. COSMOS found the exact inverse: PCPhenoAge and PCGrimAge moved,
   DunedinPACE did not. MACRO found clocks moving in the wrong direction with null mediation. No
   clock responded in all three of the best-powered trials.
2. **Selective reporting is named but unmeasured.** Borrus et al. (Aging Cell 2026) write that
   "many recent studies still report a single positive chronological clock while ignoring null
   results from mortality or pace-of-aging clocks", and show case examples. Nobody has put a
   number on it.
3. **A one-of-many significant clock is the documented signature of a false positive.** In five of
   six published intervention datasets Borrus et al. re-analysed, exactly one clock was
   significant, and four of those five lost significance under multiple-testing correction.

If the probability of appearing in an abstract depends on the result, then the between-trial
disagreement above is partly a property of the literature rather than of the biology, and any
meta-analysis over this corpus, including the ones the field is now building to qualify clocks as
surrogate endpoints, inherits the bias.

## What this is not

It is not a claim that any individual paper is misleading, and no paper will be characterised as
such. Reporting fewer clocks than were measured is normal scientific writing. The question is
whether the selection is **associated with the result**, which is a property of a corpus and not
of any author.

It is also not biology. It cannot say which clock is right.

## Corpus

Primary frame, both already curated and public, so the sample is defined by someone else and not
by us:

- **TranslAGE** (Sehgal et al., Nature Medicine 2026): 51 longitudinal interventional studies.
- **Johnson & Sinclair** (Frontiers in Genetics 2026): 41 human interventional studies.

Union, deduplicated by DOI. Inclusion: a human intervention study reporting at least one DNA
methylation clock measured before and after. Exclusion: animal studies; in vitro; reviews;
studies where no clock value is recoverable from the paper or its supplement.

Studies in the curated lists that we cannot obtain are recorded as **unretrievable** and counted,
not dropped silently. The retrieval rate is reported.

## Extraction

One row per **study x clock**. Extracted from the paper, its supplement, and its trial registry
entry where one exists.

| Field | Values |
|---|---|
| `study_doi`, `year`, `journal` | |
| `design` | RCT / single-arm pre-post / other |
| `n_analysed` | |
| `clock` | name, normalised (PCPhenoAge and PC PhenoAge are one clock) |
| `clock_generation` | 1st / 2nd / pace / other |
| `measured` | was this clock computed at all |
| `prominence` | **title / abstract / results-text / table / supplement-only / measured-but-unreported** |
| `direction` | decrease / increase / none |
| `significant` | as the paper defines it, plus whether a correction was applied |
| `effect_size`, `ci`, `p` | where recoverable |
| `registry_prespecified` | was this clock named in the registry entry before the result |

**Blinding.** Prominence is coded before significance wherever the document layout allows, and the
two are coded in separate passes, so a coder deciding "was this in the abstract" has not just read
the p-value.

**Reliability of coding.** A random 20% is double-coded. Cohen's kappa is reported for
`prominence` and `significant`. If kappa is below 0.8 the codebook is revised and the whole corpus
recoded.

## Analysis

Pre-specified. The primary test is one number.

**Primary.** Mixed-effects logistic regression, random intercept per study:

```
P(clock reaches title or abstract) ~ significant + clock_generation + design + log(n) + (1 | study)
```

The estimand is the odds ratio on `significant`. **A corpus with no result-dependent reporting
gives an odds ratio of 1.**

**Secondary.**
1. Measured-to-reported ratio per study, and its distribution.
2. Effect-size distribution of abstract-reported versus supplement-only clock results, which is the
   funnel-plot analogue.
3. Among studies reporting exactly one significant clock, how many measured three or more. This is
   the Borrus false-positive signature, counted.
4. Agreement between registry-prespecified clocks and abstract-reported clocks.
5. The same model restricted to RCTs only.

**Sensitivity.** Prominence collapsed two ways (title+abstract versus everything else; and
anything-in-main-text versus supplement-only). Results reported under both.

## What would make this come out null

Stated in advance so the null is publishable and so we cannot move the target afterwards:

- Odds ratio on `significant` with a confidence interval containing 1.
- Most studies reporting all clocks they measured.
- Supplement-only effect sizes distributed like abstract-reported ones.

Any of these is a real finding: it would mean the between-trial disagreement is biological and
the corpus can be meta-analysed as it stands, which is what the surrogate-endpoint programme needs
to be true.

## Known limits, written down now

- **Measurement is invisible when it is unreported.** A clock computed and never mentioned anywhere
  cannot be counted. This biases the measured-to-reported ratio toward 1, so the audit understates
  selective reporting rather than overstating it.
- **Two curated lists are not the population of studies.** Both include preprints and mix designs.
  Their own selection criteria are inherited.
- **Prominence is a proxy for emphasis**, not a measure of intent.
- **Corpus size.** The union is likely 60 to 80 studies after deduplication. The study-level model
  will be underpowered for interaction terms, which is why none are pre-specified.
- Coding is by one person with a double-coded subsample, not an independent team.

## Outputs

A public repository with the extraction table as CSV, the codebook, the analysis script, and a
written report. Every row traceable to a DOI and a location within that document.

# Findings, title and abstract tier

Status: the pre-specified primary analysis is complete. The finer prominence tiers
(results text, table, supplement, measured-but-unreported) are not, and need the full papers.

Corpus: 152 clock results, 43 arms, 41 studies, from Johnson and Sinclair (Front Genet 2026),
`10.3389/fgene.2026.1836446`. Every DOI verified against Crossref. Every title and abstract
pulled from PubMed by DOI.

The parser reproduces the review's own published response rates exactly, to the denominator.
The review states "GrimAge (38.1% responsiveness), DunedinPACE (36% responsiveness), and DNAm
PhenoAge (33.3% responsiveness)", with FitAge and CausAge "included in four different
interventions" and responding to none. The corpus gives 8/21, 9/25, 8/24, 0/4 and 0/4.

## 1. The primary result

A clock result is far likelier to reach a paper's title or abstract when it is significant.

|  | reached title or abstract | did not |
|---|---|---|
| significant | 36 | 11 |
| null | 34 | 71 |

- **77%** of significant clock results reach the title or abstract.
- **32%** of null clock results do.
- Raw odds ratio 6.83. Pre-specified model, logit with study-clustered robust errors:
  **OR 6.35, 95% CI [2.76, 14.63], p = 1.4e-5**.

The pre-specified condition for a null was an odds ratio of 1. The interval excludes it.

The odds ratio was independently recomputed by a hand-rolled Newton-Raphson logit, agreeing with
statsmodels to four decimals (6.3491).

## 2. The test that could have killed it

A large pooled odds ratio is consistent with a benign explanation: papers that found nothing
mention fewer clocks anywhere, and no paper selects among its own. Eighteen of forty-one studies
had no clock move at all, so this was a live alternative, not a technicality.

Conditioning on the arm removes every between-paper difference. Only the 17 arms holding both a
significant and a null clock carry information.

- significant-and-prominent rows observed: **25**, expected under no selection: **15.3**
- **z = 4.78**; every arm is small enough to enumerate, so the permutation p is computed
  **exactly** rather than sampled: **p = 1.5e-6** (a 200,000-shuffle sample gave 1e-5, which is
  that sample's floor)
- Mantel-Haenszel OR **27.4**, bootstrap 95% CI **[8.6, infinity)**. The upper limit is genuinely
  unbounded: **476 of 4,000 arm resamples (11.9%) give an infinite odds ratio**, and once more than
  2.5% of draws are infinite the 97.5th percentile is itself infinite. An earlier version reported
  [8.4, 77.2] by taking percentiles over the 3,524 finite resamples only, which put the stated
  upper limit at roughly the 86th percentile of the real distribution rather than the 97.5th. The
  lower limit, which is what the claim rests on, is barely affected.
- in **10 of 17** of those arms, every clock named in the abstract was a significant one
- in **3 of 17**, every clock named was a null one

The selection is inside papers. The benign explanation does not account for it.

Under the stricter definition, counting only clocks named in a sentence that states a result
rather than in a methods list, the effect is slightly stronger (z = 5.20, MH OR 30.8
[9.8, infinity), unbounded above for the same reason). Restricted to titles only it is directionally the same (z = 2.20) but the estimate
is infinite and the interval is withheld: only four rows reach a title, and no arm has a
prominent null clock, so there is nothing to estimate against.

## 3. Two findings that were not being looked for

**Clocks the source review's scope hides.** Twelve studies name clocks in their own abstract
that the review's tables omit, because the review tabulates next-generation clocks only.
Nineteen of the clocks so recovered are first-generation: Horvath in 7 studies, Hannum in 7.
The measured-clock denominator taken from that review is therefore a floor. This biases the
primary estimate toward the null, since the hidden clocks are mostly unreported ones.

**Abstracts that claim an aging result without naming a clock.** Nine of 41 studies (22%).
Lee et al. (2024) reports significance by generation class, "first-generation epigenetic clocks
and mitotic clocks", naming none. Michels and Binder (2024) says "we estimated several
epigenetic clocks" and never enumerates them. Nwanaji-Enwerem et al. (2021) gives a correlation
range across unnamed clocks. A reader cannot tell which instrument produced the claim, so the
claim cannot be checked. This is a distinct reporting failure from selective emphasis and it is
not measured by the odds ratio.

## 4. A correction that moved the result

The first run of this analysis gave OR 5.17 [2.41, 11.13]. It was too low, because three rows
were coded as not reaching an abstract when they do.

The review labels some clocks by their principal-component variant where the paper's own
abstract uses the base name. Van Damme et al. (2026) is tabulated as "PC GrimAge" and its
abstract is about "the GrimAge clock" throughout, reporting "highly reproducible GrimAge
estimates (<2 months measurement error)", which is the property PC clocks were built for.
Bischoff-Ferrari et al. (2025) is tabulated as "PC DNAm PhenoAge: down, GrimAge2: down,
DunedinPACE: down, PC GrimAge: X" and its abstract reports "Omega-3 alone slowed the DNAm clocks
PhenoAge, GrimAge2 and DunedinPACE". The significance pattern matches one-to-one.

The rule now applied uniformly: a PC-variant row may also be matched by its base name only when
that study has no separate row for the base clock. Where the review lists both, they are
different measurements and stay distinct.

Two of the three corrected rows are significant, so the error ran against this audit's own
hypothesis and the published figure was conservative.

## 5. A second corpus, with the outcome measured independently of the paper, but largely the same papers

The limitation stated in section 4, that `significant` is someone else's reading of the papers
being audited, is answered by a second source rather than argued away.

Sehgal et al. (*Nat Med* 2026, PMID 42629466, PMC13577923) state that they "calculate a
consistent set of 16 prominent epigenetic clocks for each study" across 51 longitudinal
interventional studies. Their results are a uniform re-analysis of the data, not an extraction of
what any paper said. That gives the classical outcome-reporting-bias design of Chan et al.
(2004): what was there, against what was said.

| | Corpus 1, Johnson and Sinclair | Corpus 2, TranslAGE |
|---|---|---|
| measured | what the reviewers recorded each paper ran | all 16 clocks, computed for every study |
| significant | the papers' own claims, as read by reviewers | uniform re-analysis, independent of the papers |
| prominent | title and abstract, extracted here | title and abstract, extracted here |

816 rows over 51 arms. 20 arms are private datasets with no publication and cannot be coded for
prominence; 20 publications remain, 7 of them already in corpus 1 and 13 new.

**The direction points the same way and is much weaker, but this is not a replication.** Of the 20
publications, only **five carry within-publication information**, and **four of those five are
already in corpus 1** (PMIDs 36052758, 37675817, 37743489, 41173838). The one genuinely new
informative publication, PMID 39069614, has one significant-and-prominent clock against **two
null-and-prominent** ones, so on its own it points the other way. The 7-of-20 overlap stated above
is the figure for the corpus; the figure for the evidence this section rests on is **4 of 5**. So
what follows is a measurement sensitivity analysis, re-scoring four of the primary corpus's own
papers against an independent significance source, plus one new paper that disagrees. It is not
independent confirmation and should not be read as any.

|  | reached abstract | did not |
|---|---|---|
| moved in the re-analysis | 9 | 69 |
| did not move | 6 | 236 |

12% of clocks that moved reach the abstract, against 2% of those that did not; raw odds ratio
5.13. Conditioning on the publication, only five papers carry information, and the within-paper
estimate is **Mantel-Haenszel OR 2.3, 9 observed against 5.9 expected, exact permutation
p = 0.046**.

**Why it is weaker, and why that is expected rather than disappointing.** The two corpora do not
share a denominator. Corpus 1 counts clocks a paper actually ran, so a null-and-unreported row is
a clock the authors computed and did not emphasise. Corpus 2 counts clocks TranslAGE could
compute from the data, most of which the original authors never ran at all. A paper cannot
selectively report a clock it never computed, so most of corpus 2's null-and-absent rows are
non-measurement rather than selective reporting. That dilutes the contrast heavily and makes the
TranslAGE estimate a **lower bound**, not a competing estimate.

The two results should therefore be read as answering different questions. Corpus 1: among the
clocks a paper ran, does emphasis depend on the result? Corpus 2: among the clocks the data could
have spoken to, does mention depend on the result? Both say yes; the first is far better powered
for the first question.

**What corpus 2 removes from the limitations list.** The outcome variable no longer depends on a
reading of the audited papers, and the measured-clock denominator is complete by construction, so
the "floor" caveat in section 3 does not apply to it.

## 6. What would overturn this

- **The outcome variable is someone else's reading.** `significant` comes from Johnson and
  Sinclair, not from the papers directly. Where an abstract states a direction or p-value for a
  clock, their coding agrees: 11 of 11 on significance, 10 of 11 on direction. That bounds the
  error; it does not clear the 82 rows that never reach an abstract.
- **One coder.** Machine prominence matched hand coding on 30 of 30 rows in a 20% sample, kappa
  1.00 for both prominence and the result-sentence flag. But the matcher and the hand codes are
  by the same person, so that is regex-versus-reader, not inter-rater reliability. The
  protocol's two-coder requirement is not discharged.
- **One source review, in effect.** TranslAGE (Sehgal et al., Nat Med 2026) is now coded as
  corpus 2 (section 5), but it contributes only one informative publication that corpus 1 does not
  already contain, so the primary estimate still rests on a single curated list. A genuinely
  separate corpus could move it.
- **Shared participants.** Ying et al. (2024) re-analysed Clement et al. (2022)'s cord-plasma
  dataset; the review tabulates both, so 18 participants appear under two study references
  (8 rows). Flagged as `dataset_shared`, not dropped.
- **Emphasis is not intent.** Reporting the clock that moved is ordinary scientific
  communication. The finding is about what the literature looks like in aggregate, which is that
  it reads as more consistent than the underlying results are. It is not a claim about anyone's
  conduct.

# Findings, title and abstract tier

Status: the pre-registered primary analysis is complete. The finer prominence tiers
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

The pre-registered condition for a null was an odds ratio of 1. The interval excludes it.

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
- Mantel-Haenszel OR **27.4**, bootstrap 95% CI **[8.4, 77.2]**
- in **10 of 17** of those arms, every clock named in the abstract was a significant one
- in **3 of 17**, every clock named was a null one

The selection is inside papers. The benign explanation does not account for it.

Under the stricter definition, counting only clocks named in a sentence that states a result
rather than in a methods list, the effect is slightly stronger (z = 5.20, MH OR 30.8
[9.6, 84.2]). Restricted to titles only it is directionally the same (z = 2.20) but the estimate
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

## 5. What would overturn this

- **The outcome variable is someone else's reading.** `significant` comes from Johnson and
  Sinclair, not from the papers directly. Where an abstract states a direction or p-value for a
  clock, their coding agrees: 11 of 11 on significance, 10 of 11 on direction. That bounds the
  error; it does not clear the 82 rows that never reach an abstract.
- **One coder.** Machine prominence matched hand coding on 30 of 30 rows in a 20% sample, kappa
  1.00 for both prominence and the result-sentence flag. But the matcher and the hand codes are
  by the same person, so that is regex-versus-reader, not inter-rater reliability. The
  protocol's two-coder requirement is not discharged.
- **One source review.** TranslAGE (Sehgal et al., Nat Med 2026) lists 51 studies and has not
  been merged. A second corpus could move the estimate.
- **Shared participants.** Ying et al. (2024) re-analysed Clement et al. (2022)'s cord-plasma
  dataset; the review tabulates both, so 18 participants appear under two study references
  (8 rows). Flagged as `dataset_shared`, not dropped.
- **Emphasis is not intent.** Reporting the clock that moved is ordinary scientific
  communication. The finding is about what the literature looks like in aggregate, which is that
  it reads as more consistent than the underlying results are. It is not a claim about anyone's
  conduct.

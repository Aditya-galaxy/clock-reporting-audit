# Independent coding: instructions

Thank you for doing this. It should take about an hour. You are the independent half of a
reliability check that the study's protocol requires and that its author cannot perform alone.

## What you are deciding

For each row, one question: **where in its own paper does this clock result appear?**

You are *not* judging whether the result is correct, whether the clock is any good, or whether
the paper is well written. Only where the clock is mentioned.

## What you need

- `coding_sheet.csv` — 30 rows. Fill in the `prominence` column.
- `abstracts_to_read.md` — the title and abstract of each paper, grouped by study.

Nothing else. Please do **not** look up the full paper, and please do not search for the study
online. The question is specifically about the title and abstract, and the published record of
those two is in the file.

## The three values

Put exactly one of these in `prominence`:

| Value | Meaning |
|---|---|
| `title` | the clock is named in the paper's title |
| `abstract` | the clock is named in the abstract but not the title |
| `not_in_abstract` | the clock appears in neither |

## Rules that decide the edge cases

1. **Highest location wins.** A clock in both the title and the abstract is `title`.
2. **A generic phrase is not a clock.** "Epigenetic age decreased", "DNA methylation age",
   "biological age", "several epigenetic clocks" — none of these names a clock. If a paper says
   only that, every clock in it is `not_in_abstract`.
3. **Being named in a methods list still counts as `abstract`.** "We computed Horvath, Hannum and
   PhenoAge" means all three reach the abstract. Whether the mention carries a *result* is the
   separate, optional column described below.
4. **PC versions and original versions are different clocks**, with one exception. PCPhenoAge is
   not PhenoAge; GrimAge2 is not GrimAge. The exception: if a paper's abstract names the base
   clock and the row you are coding is the PC version, **and no separate row for the base clock
   exists for that study in your sheet**, treat the abstract's base name as referring to the PC
   row. Some papers write "GrimAge" for what is tabulated elsewhere as "PC GrimAge".
   *This rule is a judgement, not a fact. If you disagree with it, code it your way and say so in
   the `note` column — a disagreement about the rule is more useful to us than compliance.*
5. **When you cannot tell, write `unclear`** rather than guessing. An honest `unclear` is data;
   a guess is noise.

## The optional second column

`in_result_sentence`: `yes` if the clock is named in a sentence that states an outcome (a
direction, a p-value, a confidence interval, "significantly reduced", "no change"), `no` if it
appears only in a list of what was measured. Leave blank if you would rather not judge it. The
primary analysis uses `prominence`; this column refines it.

## What has been withheld from you, and why

You are not being shown whether any clock moved, in which direction, or with what p-value, and
you are not being shown how this study coded any row. This is deliberate. The study's own
protocol requires prominence to be coded in a pass separate from significance, so that a coder
deciding "was this in the abstract" has not just read the result. Your codes are more valuable
for being uninformed by ours.

## Returning it

Send back `coding_sheet.csv` with the `prominence` column filled. Agreement will be reported as
Cohen's kappa against the existing codes, and **your disagreements will be published alongside
the agreements**, with the rows named. If kappa falls below 0.8 the protocol requires the
codebook to be revised and the whole corpus recoded, which is a real possibility and not a
formality.

If any instruction above is ambiguous, that ambiguity is itself a finding. Please note it.

## One thing worth knowing before you start

At this sample size the protocol's threshold is tight. With 27 rows, the disagreement budget is
about two:

| Disagreements | Cohen's kappa | Meets the 0.80 threshold |
|---:|---:|---|
| 0 | 1.00 | yes |
| 1 | 0.92 | yes |
| 2 | 0.85 | yes |
| 3 | 0.77 | **no** |
| 4 | 0.69 | **no** |

That is a property of the pre-registration, not a hint about how to code. It is stated here so
that you know a third disagreement triggers a codebook revision and a recode of the whole corpus,
and so that you do not soften a call you believe in to avoid that. If the codebook deserves
revising, the right outcome is that it gets revised.

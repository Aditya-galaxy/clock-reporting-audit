# Codebook

One row per **study x clock**. A clock the study measured but never mentioned is still a row,
with `prominence = measured_unreported`, if its existence is recoverable from a methods list.

| Column | Type | Allowed values | Notes |
|---|---|---|---|
| `study_doi` | str | | Primary key with `clock` |
| `year` | int | | |
| `journal` | str | | |
| `design` | enum | `rct`, `single_arm`, `other` | |
| `n_analysed` | int | | Participants with pre and post methylation |
| `clock` | str | normalised name | `PCPhenoAge`, not `PC PhenoAge` or `PC-PhenoAge` |
| `clock_generation` | enum | `gen1`, `gen2`, `pace`, `other` | gen1 = trained on chronological age |
| `prominence` | enum | `title`, `abstract`, `results_text`, `table`, `supplement_only`, `measured_unreported` | Highest location reached |
| `direction` | enum | `decrease`, `increase`, `none`, `unclear` | Decrease = younger / slower |
| `significant` | enum | `yes`, `no`, `unclear` | As the paper defines it |
| `correction_applied` | enum | `yes`, `no`, `unclear` | Multiple-testing correction |
| `effect_size` | float | nullable | Standardised where given |
| `ci_low`, `ci_high` | float | nullable | |
| `pval` | float | nullable | |
| `registry_prespecified` | enum | `yes`, `no`, `no_registry`, `unclear` | From the trial registry entry |
| `source_location` | str | | e.g. `Table 2`, `Supp Table S4, row 11` |
| `coder` | str | | Initials |
| `pass` | enum | `prominence`, `significance` | Which blinded pass produced the row |

## Coding rules that decide the edge cases

1. **Highest location wins.** A clock in both the abstract and a supplement is `abstract`.
2. **Prominence is coded first, in a separate pass from significance.** Where the layout makes
   blinding impossible, note it in `source_location`.
3. **A clock named only in Methods and never given a result** is `measured_unreported`.
4. **PC and original versions are different clocks.** PCPhenoAge is not PhenoAge.
5. **`significant` follows the paper's own threshold**, whatever it is. Whether a correction was
   used is recorded separately rather than second-guessed.
6. **Composite or system sub-scores** (e.g. SystemsAge organ scores) are one row for the composite
   unless the paper treats a sub-score as a primary outcome.
7. **When a value is unrecoverable, it is `unclear`, never a guess.**

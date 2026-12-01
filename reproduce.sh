#!/usr/bin/env bash
# Rebuild the corpus and every result from two public sources: the review's DOI and PubMed.
# Nothing here reads a file that is not fetched by an earlier step or committed to the repo.
set -euo pipefail
cd "$(dirname "$0")"

python3 scripts/fetch_johnson_sinclair.py                      # review HTML -> table rows
python3 scripts/parse_johnson_sinclair.py data/sources/johnson_sinclair_tables.json
python3 scripts/resolve_dois.py                                # refs -> DOIs, from the review
python3 scripts/verify_dois.py --write                         # DOIs checked against Crossref
python3 scripts/fetch_abstracts.py                             # titles and abstracts from PubMed
python3 scripts/code_prominence.py                             # title/abstract prominence tier
python3 scripts/add_keys.py                                    # arm and shared-dataset keys
python3 scripts/code_design.py                                 # design, keyword pass
python3 scripts/fetch_pubtypes.py                              # design, NLM types override
python3 scripts/add_missing_columns.py                         # unextracted fields, present+empty
python3 scripts/validate_prominence.py                         # machine vs hand-coded sample
python3 scripts/check_source_extraction.py                     # review's coding vs abstracts
python3 scripts/run_primary.py                                 # the pre-registered primary test
python3 scripts/within_study_test.py                           # within-arm conditional test
python3 scripts/sensitivity_definitions.py                     # three prominence definitions
echo
echo "all steps completed"

# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: 33 passed, 1 skipped. The skipped test needs the public data in `data/`; with it, 34 passed.

**Demo:** `uv run contexttrim demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Length, wording, order | `test_never_longer_than_asked`, `test_wording_and_order_never_change`, `test_odd_input_does_not_break` |
| 2. Keeps a fact with few shared words | `test_keeps_a_fact_that_shares_almost_no_words_with_the_question` |
| 3. Warnings | `test_warns_when_the_question_matches_nothing_or_nothing_fits`, `test_names_question_words_that_were_cut` |
| 4. `measure` | `test_measure_counts_a_case_only_when_every_needed_sentence_survives`, `test_few_cases_never_earn_a_safe_length`, `test_a_missing_quote_is_an_error_and_not_a_miss` |
| 5. Real questions, scored once | `scripts/final.py`, `results.json`, `test_claims_match_the_results` |
| 6. Weak sets are named | README, "Measured results" |
| 7. Self-contained page, no dataset text | `test_demo_page_is_self_contained`, `test_no_dataset_text_is_shipped`, page viewed at 1100 and 500 pixels wide |

**Known gaps**

- The lead is large only when several sentences are needed. It is small on research papers, and there is none when one sentence is enough.
- Fitted on one kind of page, it did badly on another. Not tested on company help pages.
- It does not test whether an AI answers better with the shorter text.

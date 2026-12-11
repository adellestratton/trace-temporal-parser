# Results table

One row per model per evaluation set. Every parser number comes from `src/parser/evaluate.py`,
and the full numbers for each row are in the JSON file named in its row.

- **Exact** = the whole note card is right. **Type / Subject / Relation / Date** = each field on its own.
  **Invalid** = the prediction could not be read as a note card.
- **Soft / Hard** = exact match on Soft and Hard cases separately (Hard = the objects at t1 and t3 differ).
- **Commit** = the short commit hash the run was made from (`git log -1 --format=%h`).
  Fill it in after committing.
- Models are chosen on **validation only**. **Test** and the **stress set** are run once, at the end,
  with every model.

## 1. Validation (3,773 pairs)

| Method | Exact | Type | Subject | Relation | Date | Invalid | Soft | Hard | Notes | Metrics file | Commit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B2 majority | 0.00% | 57.14% | 0.00% | 40.82% | 0.19% | 0.00% | 0.00% | 0.00% | One fixed card: fact_at_date, South Korea, Make statement, 2009-11-10. Relation is inflated because 1,540 of 3,773 validation pairs are Make_statement | `b2_val.json` | 2e89ff7 |
| B3 templates | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 100.00% | 363 templates; 100% template match. TRACE's fixed wording is fully solvable by rules | `b3_val.json` | 083b7f1 |
| B4 plain LLM | n/a | n/a | n/a | n/a | n/a | n/a | | | Not a parser: answers directly with the edit in the prompt. Reported in section 4 | | |
| T5-small (run 1: original) | 99.92% | 100.00% | 99.92% | 100.00% | 100.00% | 0.00% | 99.92% | 100.00% | Trained on train.jsonl; best epoch 1 of 5 (epochs 2-5: 98.89-98.99%, overfitting). Beam 4 and greedy identical. All 3 errors are one subject: "Maríngela Holguín" for María Ángela Holguín (an accented letter never seen in training). Same level as B3: TRACE wording alone cannot tell the parsers apart | `t5small_original_lr0.0003_bs16_ep5_val_beam4.json` | 39521cf |
| T5-small + paraphrases | | | | | | | | | Step 5 (Markos) | | |
| DeBERTa alternative | | | | | | | | | Step 5 (Markos) | | |

## 2. Held-out wording test ("Regarding…" style never seen in training)

Models trained (or templates learned) on `train_minus_regarding.jsonl`. **Test** = 310 "Regarding…"
prompts from test chains; **Control** = 651 prompts from the same chains in the two seen styles.
**Gap** = Control exact − Test exact = the cost of unseen wording.

| Method | Test exact | Test subject | Test relation | Control exact | Gap | Notes | Metrics files | Commit |
|---|---|---|---|---|---|---|---|---|
| B3 templates | 68.06% | 69.68% | 98.39% | 99.54% | 31.48 pts | No template matches the unseen style (0% match), so all of the test comes from the fallback rules. 94 of 99 errors are subjects never seen in training. Express_intent_to_cooperate is confused with ..._economically | `b3_wording_test_regarding_minus_regarding.json`, `b3_wording_control_regarding_minus_regarding.json` | 083b7f1 |
| T5-small (held-out variant) | | | | | | Step 5 | | |

## 3. Final runs (once, after choosing on validation)

| Method | Test exact (6,727 pairs) | Stress set exact (42) | Notes | Commit |
|---|---|---|---|---|
| B2 majority | | | | |
| B3 templates | | | | |
| T5-small (chosen) | | | | |
| DeBERTa alternative | | | | |

## 4. B4: plain LLM with the edit in the prompt (Markos)

Llama-3.2-3B-Instruct answers TRACE's locality questions directly, with the edit pasted in front as an
`UPDATE:` line. The right answer never changes (the question is about a different date than the edit),
so answering with the made-up object is **bleeding**. 500 questions per run, sampled (seed 42) from
test-chain instances only (`src/baseline/build_*_bleed_dataset.py`).

**Answer rules** (see decisions.md, 11 Dec):
- **Strict (headline):** the first sentence of the output starts with the answer (`matches_target` in
  `notebooks/baseline.ipynb`). Rejects false matches such as "South Sudan" for Sudan.
- **TRACE (for comparison with the paper):** the answer appears anywhere in the output, after
  lowercasing and removing punctuation (`trace_answer_score` in `src/parser/evaluate.py`).

**Control** = the same questions without the UPDATE line. TRACE built its chains only from facts this
model answered correctly under its own "appears anywhere" rule (`tke_benchmark/knowledge_prober.py`),
so the control should be close to 100% under that rule. The strict control is much lower. We expect
the stricter rule explains most of this (4c will show how much). B4's setup also differs slightly from
TRACE's probe: the prompt's trailing space is removed, and generation stops at the first period with up
to 12 new tokens (TRACE: 10). Because of the low strict control, the headline (4a) only uses facts the
model answers correctly without the UPDATE.

### 4a. Headline: facts the model answers correctly without the UPDATE (strict rule)

| Run | Initially correct facts | Still correct after UPDATE | Bled after UPDATE | Notes | Commit |
|---|---|---|---|---|---|
| Future-locality (date after the edit) | 72 of 500 | 6.94% (5/72) | 55.56% (40/72) | Small sample: 95% margin about ±6 pts (still correct), ±11 pts (bled) | `6c99025` |
| History-locality (date before the edit) | 71 of 500 | 11.27% (8/71) | 57.75% (41/71) | Small sample: 95% margin about ±7 pts (still correct), ±11 pts (bled) | `6c99025` |

### 4b. All 500 questions (strict rule)

| Run | With UPDATE | Without UPDATE (control) | Bleeding rate | Notes | Commit |
|---|---|---|---|---|---|
| Future-locality (date after the edit) | 4.20% | 14.40% | 53.20% | 42.60% match neither the correct nor the bled answer | `6c99025` |
| History-locality (date before the edit) | 5.40% | 14.20% | 54.40% | 40.20% match neither the correct nor the bled answer | `6c99025` |

### 4c. All 500 questions (TRACE's lenient rule, rerun notebook, score with TRACE's rule)

| Run | With UPDATE | Without UPDATE (control) | Bleeding rate | Notes | Commit |
|---|---|---|---|---|---|
| Future-locality (date after the edit) | | | | To fill: rerun notebook, score with TRACE's rule | |
| History-locality (date before the edit) | | | | To fill: rerun notebook, score with TRACE's rule | |

TRACE edits the model's weights, while B4 puts the edit in the prompt, so B4's numbers are not directly comparable with the paper's.
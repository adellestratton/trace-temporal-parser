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
| T5-small (run 1: original) | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 100.00% | Trained on train.jsonl, accent fix (`_fold`, decisions.md 11 Dec). Validation 100% in all 5 epochs, so epoch 1 (the first of the tied epochs) is kept. Beam 4 and greedy identical. The first version ("qxq" codes) scored 99.92%: all 3 errors were one accented name, and its lower scores in epochs 2-5 came from the same names, not from overfitting. Same level as B3: TRACE wording alone cannot tell the parsers apart. Run 1 was scored on the paraphrased validation questions only later (table 1b) | `t5small_original_lr0.0003_bs16_ep5_fold_val_beam4.json` | 9652e5a (code and data; the notebook with the fix was committed in c3407dd) |
| T5-small + paraphrases (run 2: plus_para) | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 100.00% | Trained on train_plus_para.jsonl (48,082 rows), accent fix. Best epoch 2, chosen on the average of val.jsonl and val_para_clean.jsonl (decisions.md 13 Dec); val.jsonl was 100% in every epoch. Beam 4 and greedy identical here; beam is better on the paraphrases (table 1b) | `t5small_plus_para_lr0.0003_bs16_ep5_fold_val_beam4.json` | f490f18 |
| T5-small mixed (run 5: mixed) | | | | | | | | | Step 5 (Markos): same notebook, ROUTE = 'mixed' | | |
| DeBERTa alternative | | | | | | | | | Step 5 (Markos) | | |

## 1b. Paraphrased validation (3,645 pairs, `val_para_clean.jsonl`)

The same validation chains, with every question rewritten by Gemini and checked by `filter_paraphrases.py`.
Validation data, so it may be used to compare runs; the test paraphrases are run once, at the end.
Runs that do not train on paraphrases are scored on it afterwards with notebook section 10b (no retraining).

| Method | Exact | Type | Subject | Relation | Date | Invalid | Soft | Hard | Notes | Metrics file | Commit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T5-small (run 1: original) | 4.69% | 16.93% | 17.64% | 5.27% | 17.72% | 82.28% | 4.84% | 1.70% | Scored with notebook section 10b from the saved epoch-1 checkpoint (no retraining). Greedy 4.58%. 82% invalid: dates written in words ("October 23, 2006") are copied instead of converted to ISO, so the card cannot be read; 0.00% on the 2,856 questions with dates in words, 21.67% on the 789 with ISO dates. Relations are copied from the paraphrase's wording ("Make public declaration" for Make statement), some not among the 47 labels. Paraphrase training (run 2) lifts this to 98.30% | `t5small_original_lr0.0003_bs16_ep5_fold_val_para_beam4.json` | 9652e5a |
| T5-small + paraphrases (run 2: plus_para) | 98.30% | 99.97% | 99.95% | 98.38% | 100.00% | 0.00% | 98.36% | 97.16% | Beam 4 (greedy 98.19%). 62 errors: 59 relation, 2 subject, 1 type. Top confusions: Engage in negotiation → Consult (28), Express intent to engage in diplomatic cooperation → Engage in diplomatic cooperation (10), Express intent to meet or negotiate → Engage in negotiation (8). 48 of the 62 errors fall on 5 subjects. One prediction is not one of the 47 relations ("fight with artillery and tanks"). No accented-name errors (the earlier "qxq" version had 93 errors here, 20 of them on accented names) | `t5small_plus_para_lr0.0003_bs16_ep5_fold_val_para_beam4.json` | f490f18 |
| T5-small (run 3: heldout) | 2.33% | 13.83% | 17.39% | 3.32% | 17.42% | 82.58% | 2.42% | 0.57% | Trained without the "Regarding..." style; scored with section 10b. Greedy 2.28%. Same failure as run 1 (dates in words copied: 0.00% on those 2,856 questions), and worse on ISO-date questions (10.77% vs run 1's 21.67%): less varied training wording, weaker on new wording. A full re-run at 9eb56a4 reproduced training and validation exactly | `t5small_heldout_lr0.0003_bs16_ep5_fold_val_para_beam4.json` | f490f18 |
| T5-small (run 4: heldout_plus_para) | 98.44% | 100.00% | 99.89% | 98.55% | 100.00% | 0.00% | 98.47% | 97.73% | Trained without the "Regarding..." style but with paraphrases (46,274 rows); best epoch 5, picked on the average of val_minus_regarding.jsonl and val_para_clean.jsonl. Greedy 98.41%. 57 errors: 53 relation, 4 subject; top confusions Express intent to engage in diplomatic cooperation → Engage in diplomatic cooperation (18), Engage in negotiation → Consult (18). Paraphrases fully make up for the missing style (run 3 without them: 2.33%) | `t5small_heldout_plus_para_lr0.0003_bs16_ep5_fold_val_para_beam4.json` | 8478e36 (code and data; the notebook's route change is committed with these results) |
| T5-small mixed (run 5: mixed) | | | | | | | | | Step 5 (Markos) | | |

## 2. Held-out wording test ("Regarding…" style never seen in training)

Models trained (or templates learned) on `train_minus_regarding.jsonl`. **Test** = 310 "Regarding…"
prompts from test chains; **Control** = 651 prompts from the same chains in the two seen styles.
**Gap** = Control exact − Test exact = the cost of unseen wording.

| Method | Test exact | Test subject | Test relation | Control exact | Gap | Notes | Metrics files | Commit |
|---|---|---|---|---|---|---|---|---|
| B3 templates | 68.06% | 69.68% | 98.39% | 99.54% | 31.48 pts | No template matches the unseen style (0% match), so all of the test comes from the fallback rules. 94 of 99 errors are subjects never seen in training. Express_intent_to_cooperate is confused with ..._economically | `b3_wording_test_regarding_minus_regarding.json`, `b3_wording_control_regarding_minus_regarding.json` | 083b7f1 |
| T5-small (run 3: heldout) | | | | | | Validation (val_minus_regarding.jsonl, 3,584): 100.00% in all 5 epochs, beam = greedy. Wording test and control are run once, at the end | `t5small_heldout_lr0.0003_bs16_ep5_fold_val_beam4.json` | f490f18 |
| T5-small (run 4: heldout_plus_para) | | | | | | Validation (val_minus_regarding.jsonl, 3,584): 100.00% in all 5 epochs, beam = greedy. Wording test and control are run once, at the end | `t5small_heldout_plus_para_lr0.0003_bs16_ep5_fold_val_beam4.json` | 8478e36 |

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
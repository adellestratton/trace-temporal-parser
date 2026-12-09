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
| B2 majority | 0.00% | 57.14% | 0.00% | 40.82% | 0.19% | 0.00% | 0.00% | 0.00% | One fixed card: fact_at_date, South Korea, Make statement, 2009-11-10. Relation is inflated because 1,540 of 3,773 validation pairs are Make_statement | `b2_val.json` | |
| B3 templates | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | 0.00% | 100.00% | 100.00% | 363 templates; 100% template match. TRACE's fixed wording is fully solvable by rules | `b3_val.json` | |
| B4 plain LLM | n/a | n/a | n/a | n/a | n/a | n/a | | | Not a parser: answers directly with the edit in the prompt. Reported in section 4 | | |
| T5-small | | | | | | | | | Step 5 | | |
| T5-small + paraphrases | | | | | | | | | Step 5 (Markos) | | |
| DeBERTa alternative | | | | | | | | | Step 5 (Markos) | | |

## 2. Held-out wording test ("Regarding…" style never seen in training)

Models trained (or templates learned) on `train_minus_regarding.jsonl`. **Test** = 310 "Regarding…"
prompts from test chains; **Control** = 651 prompts from the same chains in the two seen styles.
**Gap** = Control exact − Test exact = the cost of unseen wording.

| Method | Test exact | Test subject | Test relation | Control exact | Gap | Notes | Metrics files | Commit |
|---|---|---|---|---|---|---|---|---|
| B3 templates | 68.06% | 69.68% | 98.39% | 99.54% | 31.48 pts | No template matches the unseen style (0% match), so all of the test comes from the fallback rules. 94 of 99 errors are subjects never seen in training. Express_intent_to_cooperate is confused with ..._economically | `b3_wording_test_regarding_minus_regarding.json`, `b3_wording_control_regarding_minus_regarding.json` | |
| T5-small (held-out variant) | | | | | | Step 5 | | |

## 3. Final runs (once, after choosing on validation)

| Method | Test exact (6,727 pairs) | Stress set exact (42) | Notes | Commit |
|---|---|---|---|---|
| B2 majority | | | | |
| B3 templates | | | | |
| T5-small (chosen) | | | | |
| DeBERTa alternative | | | | |

## 4. B4: plain LLM with the edit in the prompt (Markos)

Accuracy uses TRACE's lenient containment rule. Bleeding rate = share of answers that contain the
made-up object.

| Run | With UPDATE | Without UPDATE (control) | Bleeding rate | Notes | Commit |
|---|---|---|---|---|---|---|
| Future-locality (date after the edit) |  4.20%  | 14.40% | 53.20% | 42.60% Contain Neither Correct nor Bled Answer| |
| History-locality (date before the edit) |  5.40%  | 14.20% | 54.40% | First run; to finish | 0% Both, 40.20% Contain Neither Correct nor Bled Answer. |

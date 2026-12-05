# Data dictionary

A field-by-field description of the data used in this project. Update it whenever a file or field changes.
Items marked *(inferred)* come from reading examples, not from documentation. Confirm or correct them.

Variant: TRACE, Llama-3.2-3B, Modify setting. Raw files live in `data/raw/trace_repo/dataset/llama/` and are never edited.

## 1. Key concepts

| Term | Meaning |
| --- | --- |
| Fact | A quadruple of subject, relation, object and time (ICEWS, 2005 to 2015). |
| Chain | All dated facts that share one (subject, relation) pair, sorted by time. |
| Instance | One edit: three consecutive events e1, e2, e3 of a chain, with the object of e2 replaced by a counterfactual one. |
| t1, t2, t3 | Dates of e1 (earlier neighbour), e2 (the edited event) and e3 (later neighbour). |
| Metric | One of seven probe prompts per instance (see section 3). |
| Soft / Hard | Soft: the objects at t1 and t3 are equal. Hard: they differ (checked on all 5,025 rows). |
| Query type | The timeline lookup a prompt needs: `fact_at_date`, `next_after` or `previous_before`. |

## 2. Raw TRACE files

### `tke_benchmark_pre_modify.json` (list of 5,025 records, pre-edit)

| Field | Type | Meaning | Example |
| --- | --- | --- | --- |
| `subject` | text | The actor (clean name, spaces) | `UN Security Council` |
| `relation` | text | Raw ICEWS label, underscores (47 distinct values) | `Impose_embargo,_boycott,_or_sanctions` |
| `edit_target_date` | ISO date | Date of the event to be edited (t2) | `2010-11-21` |
| `original_object` | text | Object of the event before the edit | `Iran` |
| `case_type` | text | `Soft` or `Hard` | `Soft` |
| `method` | text | Always `pre_modify` in this file | `pre_modify` |
| `metrics` | dict | Seven entries, each with `prompt` and `target` | see section 3 |

### `tke_benchmark_modify.json` (list of 5,025 records, post-edit, same row order)

Same as the pre-edit file, except:

| Field | Meaning |
| --- | --- |
| `old_object` | Replaces `original_object` (same value) |
| `new_object` | The counterfactual object (new) |
| `method` | Always `modify` |
| `metrics.*.target` | Reliability, generality and temporal reasoning now hold the new object; the other four are unchanged |
| `metrics.temporal_hop_*.prompt` | Now mention the new object |

### `tke_test_cases_modify.json` (list of 5,025 records, one structured edit per instance)

| Field | Type | Meaning |
| --- | --- | --- |
| `subject`, `relation`, `case_type` | text | As above |
| `edit_time` | ISO date | Date of the edit (t2) |
| `counterfactual_object` | text | The new object |
| `original_object` | text | The object before the edit |
| `history_node.time` / `.ground_truth_object` | ISO date / text | t1 and the object at t1 |
| `future_node.time` / `.ground_truth_object` | ISO date / text | t3 and the object at t3 |

### `temporal_chains.json` (list of 633 chains)

| Field | Type | Meaning |
| --- | --- | --- |
| `subject`, `relation` | text | The chain key (clean subject, raw relation) |
| `chain_length` | integer | Number of events (min 3, median 6, max 322) |
| `events` | list | The dated events, with the fields below |

Event fields (also used in `known_pure_facts.json`, 11,689 facts):

| Field | Meaning | Example |
| --- | --- | --- |
| `raw_subject`, `raw_object` | ICEWS names with underscores | `UN_Security_Council` |
| `clean_subject`, `clean_object` | Names with spaces. **Use these.** | `UN Security Council` |
| `relation` | Raw relation label | `Impose_embargo,_boycott,_or_sanctions` |
| `time` | ISO date of the event | `2005-02-28` |
| `model_generation` | Text the Llama model generated when probed *(inferred)* | `11 countries, including Iran, ...` |
| `prompt_used` | The prompt used to probe the model *(inferred)* | `On 2005-02-28, UN Security Council imposed ...` |

20 of the 633 chains contain repeated dates. Sort events by `(time, object)`.

### Other raw files (not used yet)

`tke_benchmark_insert.json` (4,862 records) and `tke_benchmark_pre_insert.json` describe the Insert setting. Records have `subject`, `relation`, `edit_target_date`, `new_object`, `case_type`, `method` (`insert`) and `metrics`, with no original object. The `gpt/` folder holds the GPT-J variant. The `news/` folder holds ICEWS-derived raw material.

## 3. The seven metrics

Each instance has seven prompts with expected answers. Every answer is one entity.

| Metric (field name) | Prompt shape | Expected answer after the edit | Query type | Date in prompt |
| --- | --- | --- | --- | --- |
| `reliability` | Completion: "On DATE, S did R to" | New object | `fact_at_date` | t2 |
| `generality` | One of about three paraphrases per relation | New object | `fact_at_date` | t2 |
| `temporal_reasoning` | "Following the activity involving X on t1, S next ..." | New object | `next_after` | t1 |
| `history_locality` | Completion on the earlier date | Object at t1 (unchanged) | `fact_at_date` | t1 |
| `future_locality` | Completion on the later date | Object at t3 (unchanged) | `fact_at_date` | t3 |
| `temporal_hop_backward` | "Question: Before ... with NEW on t2, who or what was the previous entity ...? Answer:" | Object at t1 | `previous_before` | t2 |
| `temporal_hop_forward` | "Question: After ... with NEW on t2, who or what was the next entity ...? Answer:" | Object at t3 | `next_after` | t2 |

## 4. Files created by this project (`data/processed/`)

### Structured-query format

`type: <query type> | subject: <name> | relation: <label with spaces> | date: <YYYY-MM-DD>`

Example: `type: next_after | subject: Laos | relation: Engage in diplomatic cooperation | date: 2008-10-14`

Read back with `parse_target` in `src/parser/target_format.py`, which restores the underscores in the relation. The edit is never part of the target.

### `all_pairs.jsonl`, `train.jsonl`, `val.jsonl`, `test.jsonl` (35,175 / 24,675 / 3,773 / 6,727 rows)

| Field | Meaning |
| --- | --- |
| `pair_id` | Unique id of the pair |
| `instance_id` | Row number of the instance in the raw files and in `instances.jsonl` |
| `chain_id` | `subject || relation` |
| `case_type` | `Soft` or `Hard` |
| `metric` | One of the seven metrics above |
| `query_type` | `fact_at_date`, `next_after` or `previous_before` |
| `input` | The prompt, with surrounding whitespace removed |
| `target` | The structured query string |
| `split` | `train`, `val` or `test` |

### `instances.jsonl` (5,025 rows, for end-to-end evaluation)

`instance_id`, `chain_id`, `subject`, `relation`, `edit_time`, `original_object`, `counterfactual_object`, `case_type`, `targets` (a dictionary from metric name to expected answer after the edit) and `split`.

### `splits.json` and `relations.json`

`splits.json` maps every `chain_id` (555) to its split. `relations.json` lists the 47 raw relation labels.

### Split sizes

| Split | Chains | Instances | Pairs | Hard instances |
| --- | --- | --- | --- | --- |
| Train | 397 | 3,525 | 24,675 | 250 |
| Validation | 52 | 539 | 3,773 | 26 |
| Test | 106 | 961 | 6,727 | 86 |

### Files in `results/`

`preds_<method>_<name>.jsonl` has one `{"pair_id": ..., "prediction": ...}` per line. `scores_*.json` holds the output of `evaluate.py`. `stress_set.jsonl` (to be written) has `input` and `target`.

## 5. Dataset facts

| Fact | Value |
| --- | --- |
| Instances / prompts | 5,025 / 35,175 |
| Chains in the file / used by Modify | 633 / 555 |
| Instances per used chain | mean 9.05, median 4, maximum 118 |
| Relations in the chain file / used | 98 / 47 |
| Subjects / distinct answer entities | 264 / about 53 |
| Soft / Hard | 4,663 / 362 |
| Distinct wordings | 47 each for five metrics; 139 for generality |
| Subjects with non-ASCII characters | 7 |
| Missing values | 0 |

## 6. Things to remember

- Prompts end with a trailing space, and hop prompts contain a newline before `Answer:`. Strip whitespace before training.
- Field names differ between files: `original_object` and `old_object`, `edit_target_date` and `edit_time`.
- Raw names use underscores and clean names use spaces. The timeline uses clean names for subjects and objects, and the raw label for relations.
- The subject appears word for word in every prompt. Object names appear only in the temporal-reasoning and hop prompts.
- The pre-edit file has the original answers; the post-edit file has the edited ones. The seven metrics change in different ways (see section 2).
- Seven subjects contain special characters. Check them against the T5 tokenizer.
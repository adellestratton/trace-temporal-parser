A log for each time we choose something regarding the project. To log, do the following:

- NAME, DATE, WHAT WAS CHOSEN, WHY IT WAS CHOSEN

**GENERAL IMPORTANT DECISIONS MADE**
Variant and scope: Llama-3.2-3B, Modify only (GPT and Insert: out of scope for now for timesake)
Repo Commit Hash: d7049547c335cadc0c15e2d6c9f07dbb328b9687
License Terms: open/free to use

Current Plan: Build our pipeline first, use agent later (post-Chrismas)

Timeline Source: temporal_chains.json, indexed by (clean_subject, relation) and sorted by time
Edit Source: tke_test_cases_modify.json, one record per instance

Seven Metrics: reliability, generality, temporal_reasoning, history_locality, future_locality, temporal_hop_backward, temporal_hop_forward
Three Query Types (metrics map to): fact_at_date, next_after, previous_before
Hop Count dropped (every hop is one step)

Target Format: flat string with four fields, spaces in relation labels 
Split Rule: by chain (subject, relation), 70/10/20 by instance count, seed 42. TRACE provides no training split.
    - First run: only 16 Hard instances in test, and one relation each in validation and test unseen in train.
    - The Fix (before any training): chains are grouped by whether they contain a Hard instance and each group is split 70/10/20; any relation missing from train gets one chain moved into train.
    - Final split: train 397 chains / 3,525 instances / 24,675 pairs / 250 Hard; validation 52 / 539 / 3,773 / 26; test 106 / 961 / 6,727 / 86. Query types 57.1% / 28.6% / 14.3% in every split. No unseen relations. The split is frozen.
Evaluation Plan: end-to-end on test chains; soft and hard reported separately

Findings: median 4 and max 118 instances per chain, one date per prompt, one wording per relation
Soft versus Hard: Soft means the objects at t1 and t3 are equal, and Hard means they differ (checked on all 5,025 rows). The paper describes Soft cases as sustained runs of identical consecutive objects.
Scoring: TRACE uses lowercase, punctuation-stripped substring containment. We report that for comparability and strict normalised equality as our headline.


- Adelle; 12/1/2026 (American Style for Date)
Downloaded data from repo. 

data is in the dataset/ folder. one subfolder per target model, file names are built from setup (modify, insert). 
don't need the build_, run_ files.
tke_benchmark code shows how TRACE decides that an answer is correct. need it for our answer templates and scoring.
license file shows free to use.
exact commit i downloaded (cd data/raw/trace_repo && git rev-parse HEAD): d7049547c335cadc0c15e2d6c9f07dbb328b9687

i had to rebuild my .venv environment when i created the jupyter notebook, as pandas did not work. below commands solved this issue:
deactivate rm -rf .venv (delete old environment)
brew install python@3.11 (i had a later version of python, 3.14. 3.11 is recommended for this project.)
python3.11 -m venv .venv source .venv/bin/activate (activating new environment)
python --version (checking version matched 3.11)
pip install --upgrade pip
pip install pandas jupyter ipykernel (installing pandas for notebook)
python -c "import pandas; print(pandas.__version__)" (testing it, should print a version of pandas)

should ensure your interpreter is inside .venv

the jupyter notebook is beginning to explore the code, across the files. will complete it tomorrow.

tke_benchmark_pre_modify.json = 5,025 instances with original answers (our unedited-world check)
tke_benchmark_modify.json = same 5,025 rows, same order, but with edits applied (our questions and expected answers)
tke_test_cases_modify.json = one clean structure record per instance -- edit_time, counterfactual_object, original_object, history_node (time and object), future_node (our edit instruction, and the structured input for the timeline)
temporal_chains.json = 633 chains -- each with subject, relation, chain_length, events (our timeline's data source)
known_pure_facts.json = 11,689 facts the model recalled with raw and clean names (could help with entity normalization)

our pipeline should get two inputs, the edit record and the question bc it is structured input (edit_time and counterfactual_object).

the 5,025 instances comes from only 555 chains... lots of them only differ by date.

all seven metrics reduce to 3 query types with a aset answer from timeline lookup:
QUERY TYPE                  METRICS                                     DATE IN PROMPT
fact AT date                reliability, generality, history, future    t2, t2, t1, t3
next AFTER anchor           temporal reasoning, forward hop             t1, t2
previous BEFORE anchor      backward hop                                t2

a lot of the data is soft, though. need to find out what soft vs hard really means. i will do that tomorrow.

- Adelle; 12/2/2026
ran checks throughout data, finished my first .ipynb file.

Total instances: 5025. Matches the paper's count for this variant, so I have the right file.
method: pre_modify, 5025. Every row says pre_modify, because I loaded the pre-edit file. Nothing is wrong. The post-edit file says modify.
Soft 4,663, Hard 362. Only 7.2% of cases are Hard.
264 unique subjects, 47 unique relations. Many different actors but a small, fixed set of relation types.
Most common relation share: 0.2068. About 20.7% of all instances use a single relation (1,039 rows). This also matches what the paper reports, which is a second confirmation that my file is the right one.

Small relation count (47) means our parser's most importance choice is picking 1 of 47 labels.


reliability -> 47 distinct templates
generality -> 139 distinct templates
temporal_reasoning -> 47 distinct templates
history_locality -> 47 distinct templates
future_locality -> 47 distinct templates
temporal_hop_backward -> 47 distinct templates
temporal_hop_forward -> 47 distinct templates


Prompts are templated! So we need to create stress tests... 30-50 questions in our own words.


1.  Which TRACE variant are you using (Llama-3.2-3B, GPT-J-6B, or both), and which setups (Modify, Insert, or both)? Why?

Llama-3.2-3B, Modify only for now. Insert can be added later because it has its own files in the same folder.

2.  How many instances, chains, and relations does your chosen variant contain? Do these match the paper?

5,025 instances (matches the paper), 555 chains used out of 633 in the chains file, 47 relations, 264 subjects

3.  For each of the seven metrics, what does the prompt look like and what is the expected answer type (entity, date)?

Five are sentence completions (reliability, generality, temporal reasoning, history, future) and two are 'Question: ... Answer:' prompts (backward and forward hop). Every answer is one entity from a pool of about 53

4.  Which of the seven prompts mention the edited (counterfactual) object, and which do not? 

Only the two hop prompts. The others never state the edit, and temporal reasoning mentions the original object at t1

5.  Which fields can you get from the prompt text alone, and which only from the metadata?

From the prompt: subject, relation wording, one date, and the kind of question. 
Only from the metadata: the counterfactual object, neighbour objects and the chain

6.  What does a Soft case look like in the data compared with a Hard case, and how many of each exist?

4,663 Soft and 362 Hard. Neither neighbour differs means Soft, exactly one differs means Hard, both differ splits 72 Soft and 28 Hard. Soft means ??? and Hard means ???


7.  Do hop prompts ever ask for more than one step?

In every example seen they ask for the previous or next entity, so hop count is a constant. 

8.  How are entity names written? Are there disambiguation tags, underscores, or odd characters?

Clean names with spaces in prompts and clean fields, raw names with underscores in raw fields. No disambiguation tags seen in samples. The build script counts non-ASCII subjects.

9.  How are dates written? Any missing or inconsistent formats?

ISO format, no missing values, exactly one date in each prompt (the build script asserts this)

Soft vs Hard Cases:
Soft means (t1) equals (t3), and Hard means they differ; also explains the confusing "both neighbors differ" cases. The 72 soft are where both neighbors differ from the original object but equal each other. The 28 hard  are where they differ from the original and from each other.

Unused chains: 78 of 633 chains give no Modify instance. 76 of them have relations absent from Modify (52 relations). The reason is unconfirmed, and it doesn't affect results.

Adelle; 12/3/2026

Seven subjects contain non-ASCII characters (Abdullah Gül, Gerhard Schröder, Ibrahim Boubacar Keïta, Kōichirō Genba, María Ángela Holguín, Oluṣẹgun Ọbasanjọ, Raúl Castro). check the T5 tokenizer round trip, we have to plan to match predicted subjects to the timeline's names.

- Markos 12/5/2026

The TRACE paper reports chronological bleeding when the counterfactual is introduced into the weights of the model. 
We do not intend to use this altered model; instead, we want to introduce the counterfactual in the prompt. 
Decision: develop a baseline that demonstrates temporal bleeding when the counrterfactual is introduced in the prompt.

The inference is run simalarly to the code of the TRACE paper. Examples where the original code is mimicked: no template used, do_sample=False (we want the highest-scoring token), padding choices for forming batches.


Adelle; 12/9/2026
We need sets/tests because the parser could memorize the templates without understanding the questions. 
A few regex rules are expected to do the same, too. They're test only, not used for training/model selection.

Free-form Stress Set (`data/processed/stress_set.jsonl`): can the parser handle questions in everyday wording that TRACE never uses? The neural parser has to beat our baseline B3.

    Writing: 42 questions written by hand by me; all gold targets written
    independently by you (Markos).  The script enforces this
    (`written_by` ≠ `gold_by`). No LLM wrote any question: the paraphrase experiment
    trains on LLM-written text, and an LLM-written stress set would only measure whether
    the parser learned that LLM's style.

    Source of facts: Every question uses a real event from a **test chain** (ICEWS
    records in `temporal_chains.json`), so the parser has never seen the subject's chain
    in training and every question has a real answer. This also lets the set run
    end-to-end through the timeline in Step 8.

    Checks (`src/parser/build_stress_set.py`): relation is one of the 47 labels;
    valid ISO date; subject copied exactly; date present in the text (ISO or in words);
    chain exists and is not a train chain; no copied TRACE prompt; target survives the
    `parse_target` round trip; warning if a question reuses a TRACE verb phrase.

    Contents:
    - Query types: 20 `fact_at_date`, 14 `next_after`, 8 `previous_before`
    - All 34 relations that occur in test chains (the other 13 of the 47 have no test chain)
    - 30 distinct subjects
    - Tagged hard cases (counts from the script summary): {'date_words': 22, 'passive': 4, 'multi_rel': 34, 'date_first': 5, 'punct_name': 16, 'near_dup': 3, 'long_name': 3, 'non_ascii': 1}
    Tags: dates in words, date before the subject, passive sentences, long names,
    names with punctuation, a non-ASCII name (Oluṣẹgun Ọbasanjọ), near-duplicate
    subjects (Military (South Sudan) vs South Sudan; Special Court (Sierra Leone)),
    and subjects with several relations, where the verb decides the relation.

    Gold check. Markos wrote all 42 gold targets independently; all 42 matched my intended query on every field (0 disagreements).

Held-Out Wording Test (`data/processed/heldout_wording/`): can the parser handle a TRACE wording style it was never trained on? It's the 
controlled test: same events, wording differs.
    - Generality prompts are labelled by their opening words (`label_style` in
    `src/parser/build_wording_test.py`): `specific_entity` ("The specific entity…"),
    `regarding` ("Regarding the…"), `on_date` ("On D, the…"). Every generality prompt
    matches exactly one style. Train counts: 1,239 / 1,144 / 1,142.
    - Held-out style: **`regarding`**. Only generality prompts in that style are
    removed. The other six metrics stay. Train: 24,675 → 23,531 pairs. Val:
    3,773 → 3,584 pairs. Val is filtered too, so model selection never sees the
    held-out style.
    - A variant of T5 is trained on `train_minus_regarding.jsonl`, with its checkpoint
    chosen on `val_minus_regarding.jsonl`. It is scored on
    `wording_test_regarding.jsonl` (310 test pairs, 78 chains, 27 relations) and on
    `wording_control_regarding.jsonl` (651 pairs from the same test chains in the two
    seen styles). Because the chains are identical, the exact-match gap between the
    two measures the cost of unseen wording alone.
    - All 47 relations remain in training. One relation, `Accuse_of_human_rights_abuses`,
    has only `regarding`-style generality prompts in train, so the variant sees no
    generality prompt for it. Expect errors there. (Each style has one relation like this.)
    - If paraphrases are ever used to train this variant, paraphrase from
    `train_minus_regarding.jsonl` and drop any paraphrase that starts with
    "Regarding the" or contains "the target was", so the held-out wording cannot
    leak back in.

This is the guiding for our LLM paraphrase experiment too. If training on paraphrased questions narrows the
drop on these tests, the parser learned meaning rather than word positions.


Parser input: the question only; the UPDATE format is for B4 only

**Decision:** The parser (T5-small, P1; the DeBERTa alternative, P2; and the rule
baseline B3) reads **only the question** and writes a note card with **one date**: the
date the question asks about. The edit (the made-up fact) is never shown to the
parser. It goes straight to the timeline as structured data from
`tke_test_cases_modify.json` (subject, relation, edit date, new object).

The format `UPDATE: <edit sentence>. <question>` is used **only for baseline B4**, where a plain chatbot has to read the edit from text by itself.

| Option | Parser input | Dates on the note card | Used for |
|---|---|---|---|
| A (chosen) | The question only | One: the date asked about | P1, P2, B3 |
| B | `UPDATE: <edit>. <question>` | Two: the edit date and the asked date | B4 only |

**Why option A:**
- The edit record already gives the edit date and the new object as clean data.
  Making the parser re-read them from text adds a way to fail and gains nothing.
- Every TRACE question holds exactly one date, and the note card has one date box.
  With the UPDATE text, the parser would have to guess which of two dates goes in
  the box.
- The timeline already scores 100% with correct note cards plus the edit record
  (B0), so option A solves the task end to end.
- Keeping the edit out of the text is what prevents chronological bleeding. The
  timeline changes exactly one dated line, so neighbouring dates cannot be affected.
  B4 shows what happens otherwise: about 25% correct on nearby dates in the first run.

**Possible extension (out of scope for the midway report).** Option B, "read the edit
from free text", would need a second output (edit date, new object).

Markos; 12/10/2026
Created augmented (paraphrased) data through Gemini API. Since the original wording was avoided, a mix of the augmented and the original data was created.
Decision: use 1/3 original and 2/3 augmented data.
Note: train\_mixed, val\_mixed and test\_mixed are to be used for parser training/evaluation.

Adelle; 12/10/2026 — replaces the "_mixed" note above (Markos, 12/10/2026)
- Split files renamed back to train/val/test.jsonl (the frozen names used by B2, B3,
  build_wording_test.py and evaluate.py). Contents unchanged. Do not rerun
  merge_into_mixed_dataset.py, which would rename them again.
- Paraphrases are checked by src/parser/synthetic_data/filter_paraphrases.py:
  exact subject, correct date with year, correct time direction, no LLM comments, no
  "Regarding the..." style. Train: 23,407 of 24,675 kept; val: 3,645 of 3,773.
- Training uses data/processed/paraphrase_clean/train_plus_para.jsonl: ALL original
  questions plus the clean paraphrases (48,082 rows), so "with vs without paraphrases"
  compares train.jsonl against train_plus_para.jsonl.
- Held-out wording variant uses train_plus_para_minus_regarding.jsonl (46,274 rows).
- Checkpoints are chosen on the original val.jsonl. I feel like the official test should stay test.jsonl.
- Rows in *_plus_para files repeat pair_ids: never use them as --gold in evaluate.py.

Adelle; 12/10/2026
Agreed on decision
two training routes, both reported.
- Route A (Adelle, branch parser-t5-original): train.jsonl, then train_plus_para.jsonl (originals + filtered paraphrases).
- Route B (Markos, branch parser-t5-mixed): train_mixed.jsonl.
- Same settings on both routes: T5-small, seed 42, same learning rate, epochs and decoding.
- Every model is scored with evaluate.py on the SAME files: test.jsonl (original TRACE), test paraphrases, stress_set.jsonl, and the held-out wording test/control files.
- Both routes go in the report. Comparing them shows the effect of training on real vs.
  augmented data, and whether the model has learned Gemini's wording style.

Adelle; 12/11/2026: 
answer-checking rules
- Full system: strict = exact match after cleaning (strict_answer_score in evaluate.py).
  The timeline returns a bare entity, so exact equality is the fair strict rule.
- B4 (chatbot): strict = the first sentence of the output starts with the answer (matches_target in
  baseline.ipynb). A chatbot keeps writing after the answer, so exact equality would be unfair to it.
  Both strict rules reject false matches that TRACE's rule accepts ("South Sudan" for Sudan,
  "Nigeria" for Niger).
- TRACE's lenient rule (trace_answer_score) is reported beside every strict number, for comparison
  with the paper.

understanding B4
- Why the B4 control is low (14.4% future, 14.2% history, strict rule): TRACE built its chains only from
  facts Llama-3.2-3B answered correctly under its own "appears anywhere" rule
  (tke_benchmark/knowledge_prober.py), so the strict rule rejects many answers TRACE counted as known.
  B4's setup also differs slightly from TRACE's probe (trailing space removed; generation stops at the
  first period, up to 12 new tokens vs. TRACE's 10). Scoring the predictions with TRACE's rule
  (results table 4c) will show how much the rule itself explains.
- B4 headline: among facts the model answers correctly WITHOUT the UPDATE line (strict rule), the share
  still correct and the share that bled after the UPDATE (results table 4a: 72 and 71 facts). The overall
  numbers on all 500 questions are reported too (4b). These samples are small (95% margin about ±6-11
  points); more rows would make them firmer.

T5 run 1 (ROUTE = original)

Run name: t5small_original_lr0.0003_bs16_ep5. Code and data from commit 39521cf (the split files are unchanged since). Notebook: notebooks/02_train_t5_parser-2.ipynb. 
Settings: google-t5/t5-small, learning rate 3e-4, batch size 16, 5 epochs, warm-up 5%, weight decay 0.01, seed 42, prefix "parse temporal query: ", maximum lengths 82 (question) and 59 (note card), nothing cut off. These are the shared settings for every route; Route B changes only ROUTE.
Tokenizer: 9 characters are missing from T5's vocabulary (Á í ï ú ō ṣ ẹ Ọ ọ). Before tokenizing they are swapped for codes qxq0q ... qxq8q, and swapped back after generating. All 264 subjects and all note cards come back unchanged.
Overfit check on 50 training pairs: 100% exact match, so the training code works.
Checkpoint chosen by validation exact match. Validation: 99.92% exact (3,770 of 3,773) with both beam 4 and greedy; type, relation and date 100%. Best epoch 1; epochs 2-5 scored 98.89-98.99% while the training loss kept falling (overfitting), so the epoch-1 checkpoint is kept.
All 3 errors are María Ángela Holguín, written "Maríngela Holguín". Only ú (Raúl Castro) occurs in training, so the model has seen almost none of the swap codes. Oluṣẹgun Ọbasanjọ (21 test pairs, 1 stress question) uses 4 characters never seen in training and is at risk.
Decision: keep the parser unchanged. In the pipeline, match each predicted subject to the closest subject the timeline knows, and report parser scores before and after matching. Decided on validation only, before any test run.
Results table: B2, B3 and T5 run 1 now have their commit hashes (the commit the run was made from).

Adelle; 12/11/2026: 
characters T5 cannot read, new method (replaces "keep the parser unchanged" above)
- Problem: on the original validation questions, every error of runs 1-3 was an accented subject
  (run 1: 3, run 2: 22, run 3: 7). The "qxq" codes split into several pieces and almost never occur
  in training (only ú, Raúl Castro), so the model did not learn to copy them: run 2 wrote
  "Kōichirq4q Genba" and looped on "Holguíngela", which also broke the relation and date.
- New method (notebook section 5b): each of the 9 missing characters is replaced by its plain letter
  in questions and note cards ("Kōichirō Genba" -> "Koichiro Genba"). After prediction, the subject
  is looked up in a table of the known subjects in plain letters and the real name is put back.
  The table comes from the subject names in the event chains. No two of the 264 subjects become
  the same plain name, so the way back is exact. Both tables are saved with each checkpoint
  (char_map.json, subject_restore.json).
- Found on validation only; no test set has been run.
- All runs are redone with the new method so they stay comparable. New run names end in "_fold";
  the files of the earlier runs are kept for the record.
- Subject matching in the pipeline (Step 7) stays as an extra safety net.

Adelle; 12/13/2026: 
picking the best epoch, and corrections
- Picking the best epoch (replaces "Checkpoints are chosen on the original val.jsonl" in the 12/10 entry):
  routes that train on paraphrases (plus_para, mixed) pick the epoch with the best AVERAGE exact match on
  val.jsonl and val_para_clean.jsonl. The other routes pick on val.jsonl (original, heldout), or on
  val_minus_regarding.jsonl (heldout_plus_para). This is what the training notebook already does, so no
  run has to be redone. Both are validation files; the test files are still run only once, at the end.
  For runs 1 and 2 the choice changes nothing on val.jsonl, which was 100% in every epoch.
- To compare runs fairly, every run is also scored on val_para_clean.jsonl. Runs that do not pick on it
  are scored afterwards with notebook section 10b, which loads the saved checkpoint (no retraining).
- Correction to the 12/11 run 1 entry: the drop after epoch 1 (99.92% -> 98.89-98.99%) was NOT
  overfitting. With the accent fix, run 1 scores 100% on validation in all 5 epochs; the drop came from
  the accented names. Run 1 (_fold): 100.00% on val.jsonl. Run 2 (_fold): 100.00% on val.jsonl, 98.30%
  on val_para_clean.jsonl (beam 4).
- Correction to the 12/11 accent-fix entry: the files of the "qxq" runs were replaced by the _fold runs
  in the repo; they remain in the Git history (run 1: commit cb9862e, run 2: commit 6ffbec0).
- Paraphrased validation, run 2: 59 of 62 errors are a wrong relation between relations with close
  meanings (mostly Engage in negotiation -> Consult). One prediction is not one of the 47 relations, so
  the pipeline (Step 7) must check every predicted relation against the 47 labels.

Adelle; 12/13/2026: 
run 1 on paraphrased validation, and run 3
- Run 1 (original, _fold), scored with section 10b from its saved checkpoint, no retraining:
  4.69% exact on val_para_clean.jsonl (run 2: 98.30%). 82% of its outputs cannot be read: dates
  written in words are copied instead of converted to ISO (0.00% on the 2,856 such questions).
  Paraphrase training is what makes the parser handle reworded questions.
- Run 3 (heldout, _fold): 100.00% on val_minus_regarding.jsonl in all 5 epochs.

Adelle; 12/13/2026: 
run 3 on paraphrased validation (10b): 2.33% (run 1: 4.69%, run 2: 98.30%). Re-runs of runs 1 and 3 from scratch reproduced training loss and predictions exactly (seed 42).

Adelle; 12/13/2026: 
run 4 (heldout_plus_para)
- Picks its epoch on the average of val_minus_regarding.jsonl and val_para_clean.jsonl, like the other
  paraphrase routes (Option B); this corrects the earlier note that it picks on val_minus_regarding.jsonl
  alone. val_para_clean.jsonl holds no "Regarding the..." question, so the held-out wording test stays clean.
- Result: 100.00% on val_minus_regarding.jsonl; 98.44% on val_para_clean.jsonl (best epoch 5).
  Paraphrases make up for the missing style (run 3 without them: 2.33%).
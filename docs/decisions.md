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


A log for each time we choose something regarding the project. To log, do the following:

- NAME, DATE, WHAT WAS CHOSEN, WHY IT WAS CHOSEN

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
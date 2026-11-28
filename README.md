Teammates: Emma-Adelle Stratton and Markos Theocharis-Kremmydas

To run this project, install:
pip install -r requirements.txt

The project is organized as:
• data/raw/ for the original TRACE files
• data/processed/ for your generated pairs and splits
• notebooks/ for exploration
• src/parser/, src/timeline/, src/pipeline/ for your code
• models/ for saved checkpoints
• results/ for scores and tables
• tests/ for your unit tests
• docs/ for notes such as decisions.md

TRACE Temporal Parser Project

PROBLEM STATEMENT:
LLMs are prone to anachronistic responses. For example, when prompting about 19th century
events, an LLM might erroneously assume that electricity was already widely available.
The main reason for that is that temporal cues are not included in their training; they are only
trained on contemporary data and the representations that they learn reflect the current state of
the world. By comparison, their historical knowledge constitutes a much weaker signal, which is
often drowned by the learned (anachronistic) correlations.

Such behaviour is particularly harmful for applications related to history. As historians rely more
and more on LLMs to aid them in processing primary sources, subtle LLM anachronisms could
degrade the quality of their research. Furthermore, automated knowledge extraction (such as
creating knowledge graphs out of historical documents) could also suffer in a similar way. On the
other hand, an ideal anachronism-proof LLM would contain accurate representations of different
eras, which would make it useful for both academia and education.
In this project we tackle the lack of temporal awareness of LLMs, thus addressing the root cause
of anachronisms. We aim to build an architecture (inspired by current research trends), which can
significantly limit the occurrence of anachronisms and be significantly more robust in historical
contexts.


DATASET:
This project will use the TRACE (Temporal Reasoning And Chronological Editing) benchmark,
a benchmark designed to evaluate temporal reasoning and chronological consistency in language
models. TRACE is based on the Integrated Crisis Early Warning System (ICEWS) event
database, which contains records of political and social events spanning 2005-2015. The
benchmark’s event chains, temporal annotations, and natural language questions will provide us
with supervised training examples.

The first stage will involve examining the existing prompt templates and associated event
metadata across its seven evaluation dimensions. These will be used to identify the temporal
information required to interpret each question, including the relevant subject, relation, reference
event, anchor date, temporal direction, and number of required chronological steps.
Using this, we will construct input-output pairs for supervised training. The input will be natural-
language temporal questions, while the target output will be a structured representation of the
temporal query in a tuple format (for now, as this format may change). Where possible, these
representations will be generated automatically from the underlying event-chain metadata and
validated against the original benchmark records. This will reduce the need for manual
annotation while ensuring that the training examples remain grounded in TRACE’s actual tasks.
The resulting dataset will be divided into training, validation, and test sets. Examples derived
from the same underlying event chain will be kept within the same split, to avoid data leakage.
The official TRACE evaluation cases will be reserved for final evaluation rather than used to
train the temporal parser.


PROJECT METHODOLOGY AND ARCHITECTURE:
The proposed system follows a neuro-symbolic architecture that separates the interpretation of
temporal information from chronological retrieval and reasoning. This follows a map of five
steps:
1. Input Question
2. Trained Temporal Parser
3. Structured Temporal Query
4. Timeline Retrieval System
5. Answer Generation
Below is each step explained:
1. Input Question
The system receives a text-based question relating to a chronological event. Questions
will be drawn from the TRACE benchmark, which provides different categories of
temporal prompts designed to evaluate an LLM’s ability to maintain chronological
consistency.

2. Trained Temporal Parser (T5-small with an alternative option to use DeBERTa-v3-small)
The initial input is passed to a fine-tuned neural network that will identify and extract its
temporal information.
Our proposed model is T5-small, an encoder-decoder transformer that will be fine-tuned
to convert natural-language questions into structured temporal representations.
Alternatively, we may also use DeBERTa-v3-small, an encoder-based transformer
adapted for temporal information extraction and classification if T5-small fails to perform
as expected.

The parser will be trained using supervised examples from the TRACE dataset. It should
identify information such as (but not limited to):
● Subject - The entity being discussed
● Relation - The event being queried
● Anchor event and date - The event or date used as the temporal reference
● Temporal direction - Whether the quest concerns an event before, during, or after
the reference point
● Hop count - The number of chronological steps required, where applicable
The output will be a structured representation of the original question, not a natural-
language answer.

3. Structured Temporal Query
The parser’s output will be converted into a standardized structured query (maybe as a
JSON object). For example:
{
"case_id": 1042,
"subject": "Prime Minister of Japan",
"relation": "make a visit to",
"chronological_chain": {
"t1_history": {"timestamp": "2008-05-04", "object": "China"},
"t2_target": {"timestamp": "2009-02-18", "orig_object": "United States",
"new_object": "South Korea"},
"t3_future": {"timestamp": "2010-06-25", "object": "Canada"}
},
NOTE: The above example is not the final representation. This is an estimate on what the
structure may look like.
This representation allows the retrieval system to operate on explicitly identified
temporal information rather than relying on the language model to independently
interpret chronological relationships.


4. Timeline Retrieval System
The structured query is passed to a symbolic retrieval component that accesses a
chronological database of relevant events.
The database will organize events according to their subjects, relations, and timestamps.
This will allow the system to retrieve facts associated with a particular date or identify
the preceding or following event in a chronological sequence.
The retrieval component will also account for modifications to existing events, as
required by the TRACE benchmark. It must preserve the chronological consistency of
surrounding events when an individual event is modified.
This component will be implemented first by using Python-based data structures or a
lightweight database.

5. Answer Generation
The retrieved information is passed to an answer-generation component, which produces
the final response to the original question.
The initial implementation will prioritize a deterministic, template-based generation
approach to make sure that answers accurately reflect the retrieved information.
The answer will then be evaluated against the corresponding ground truth provided by the
TRACE benchmark.


TEAM ROLES AND DRAFT TIMELINE:
As regards the workload, the project can be split into two roughly equal parts: training the deep
neural network that extracts the temporal information and creating the agentic framework (as
well as the events timeline). This agentic framework will allow the agent to consult the deep
neural network and the timeline as tools.
For Part 1, both team members will take part in the development of the deep neural network, by
investigating slightly different architectures and training methods. The best model will be
selected for use by the agent. This part will be given priority and will be completed before the
midway report deadline.
For Part 2, one team member will focus on the event timeline (which the model will have to
query when in need of historical data), while the other one will focus on the harness and on how
the agent can use the tools. This part is expected to be completed before or during the Christmas
vacation.
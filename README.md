
# TRACE Temporal Parser Project

**Team Members:** Adelle Stratton and Markos Theocharis-Kremmydas

## 1. Project Overview

### Problem Statement

Large Language Models (LLMs) are prone to producing anachronistic responses. For example, when prompted about nineteenth-century events, an LLM might erroneously assume that electricity was already widely available. The main reason for that is that temporal cues are not included in their training; they are only trained on contemporary data and the representations that they learn reflect the current state of the world. By comparison, their historical knowledge constitutes a much weaker signal, which is often drowned by the learned (anachronistic) correlations.

Such behavior is particularly harmful for applications involving history. As historians increasingly rely on LLMs to assist in processing primary sources, subtle anachronisms can undermine the quality and reliability of their research. Automated knowledge extraction, such as constructing knowledge graphs from historical documents, may also suffer from similar problems.

An ideal anachronism-resistant LLM would maintain accurate representations of different historical periods, making it a valuable tool for both academic research and education.

**This project addresses the lack of temporal awareness in LLMs by developing an architecture designed to reduce anachronistic outputs and improve their reliability in historical contexts.**

## 2. Dataset

### TRACE: Temporal Reasoning and Chronological Editing

This project will use the **TRACE (Temporal Reasoning And Chronological Editing)** benchmark, designed to evaluate temporal reasoning and chronological consistency in language models.

TRACE is based on the Integrated Crisis Early Warning System (ICEWS) event database, which contains records of political and social events spanning 2005–2015. Its event chains, temporal annotations, and natural-language questions will provide supervised training examples for the temporal parser.

### Dataset Preparation

The first stage will involve examining the existing prompt templates and associated event metadata across TRACE's seven evaluation dimensions.

These will be used to identify the temporal information required to interpret each question, including:

- **Subject:** The entity being discussed.
- **Relation:** The event or relationship being queried.
- **Reference event:** The event used as a temporal reference.
- **Anchor date:** The relevant date associated with the reference point.
- **Temporal direction:** Whether the question concerns an event before, during, or after the reference point.
- **Hop count:** The number of chronological steps required, where applicable.

Using this information, we will construct input-output pairs for supervised training.

The input will consist of natural-language temporal questions, while the target output will be a structured representation of the temporal query (initially using a tuple-based format, subject to revision).

Where possible, these representations will be generated automatically from the underlying event-chain metadata and validated against the original benchmark records. This will minimize manual annotation while ensuring that training examples remain grounded in TRACE's actual tasks.

The resulting dataset will be divided into training, validation, and test sets. Examples derived from the same underlying event chain will remain within the same split to prevent data leakage.

The official TRACE evaluation cases will be reserved for final evaluation rather than used to train the temporal parser.

## 3. Project Methodology and Architecture

The proposed system follows a neuro-symbolic architecture that separates the interpretation of temporal information from chronological retrieval and reasoning.

The architecture consists of five stages:

```text
1. Input Question
       |
       v
2. Trained Temporal Parser
       |
       v
3. Structured Temporal Query
       |
       v
4. Timeline Retrieval System
       |
       v
5. Answer Generation
       |
       v
   Final Answer
```

### 3.1. Input Question

The system receives a text-based question relating to a chronological event.

Questions will be drawn from the TRACE benchmark, which provides different categories of temporal prompts designed to evaluate an LLM's ability to maintain chronological consistency.

### 3.2. Trained Temporal Parser

**Proposed architecture:** T5-small  
**Alternative:** DeBERTa-v3-small

The initial input is passed to a fine-tuned neural network that identifies and extracts its temporal information.

Our proposed model is **T5-small**, an encoder-decoder transformer that will be fine-tuned to convert natural-language questions into structured temporal representations.

Alternatively, we may use **DeBERTa-v3-small**, an encoder-based transformer adapted for temporal information extraction and classification, if T5-small does not perform as expected.

The parser will be trained using supervised examples from the TRACE dataset.

It should identify information including, but not limited to:

| Component | Description |
|---|---|
| Subject | The entity being discussed. |
| Relation | The event or relationship being queried. |
| Anchor event and date | The event or date used as the temporal reference. |
| Temporal direction | Whether the query concerns an event before, during, or after the reference point. |
| Hop count | The number of chronological steps required, where applicable. |

The parser's output will be a structured representation of the original question, **not a natural-language answer**.

### 3.3. Structured Temporal Query

The parser's output will be converted into a standardized structured query, potentially using a JSON object.

For example:

```json
{
  "case_id": 1042,
  "subject": "Prime Minister of Japan",
  "relation": "make a visit to",
  "chronological_chain": {
    "t1_history": {
      "timestamp": "2008-05-04",
      "object": "China"
    },
    "t2_target": {
      "timestamp": "2009-02-18",
      "orig_object": "United States",
      "new_object": "South Korea"
    },
    "t3_future": {
      "timestamp": "2010-06-25",
      "object": "Canada"
    }
  }
}
```

> **Note:** This is a preliminary example, not the finalized representation. The structure may change as the project develops.

This representation allows the retrieval system to operate on explicitly identified temporal information rather than relying on the language model to independently interpret chronological relationships.

### 3.4. Timeline Retrieval System

The structured query is passed to a symbolic retrieval component that accesses a chronological database of relevant events.

The database will organize events according to their subjects, relations, and timestamps. This will allow the system to:

- Retrieve facts associated with a particular date.
- Identify preceding or following events in a chronological sequence.
- Navigate chronological event chains.
- Account for modifications to existing events, as required by the TRACE benchmark.

The retrieval component must preserve the chronological consistency of surrounding events when an individual event is modified.

The initial implementation will use Python-based data structures or a lightweight database.

### 3.5. Answer Generation

The retrieved information is passed to an answer-generation component, which produces the final response to the original question.

The initial implementation will prioritize deterministic, template-based generation to ensure that answers accurately reflect the retrieved information.

The generated answer will then be evaluated against the corresponding ground truth provided by the TRACE benchmark.

## 4. Team Roles and Draft Timeline

The project workload can be divided into two roughly equal components:

1. **Temporal Parser Development:** Training the deep neural network responsible for extracting temporal information.
2. **Agentic Framework Development:** Creating the event timeline and the framework through which the agent interacts with the parser and timeline as tools.

### Phase 1: Temporal Parser Development

Both team members will participate in developing the deep neural network, investigating different architectures and training methods.

The objective is to compare the resulting models and select the best-performing architecture for integration into the agentic framework.

**Priority:** This phase will be completed before the midway report deadline.

### Phase 2: Agentic Framework and Timeline Development

Following the initial development of the temporal parser, the workload will be divided between the two team members:

| Responsibility | Focus |
|---|---|
| Event Timeline | Developing the chronological event database that the model will query when historical information is required. |
| Agent Harness | Developing the framework through which the agent interacts with the temporal parser and retrieval tools. |

The two components will subsequently be integrated to produce the complete system.

**Target completion:** Before or during the Christmas vacation.

## 5. Project Structure

The repository is organized as follows:

```text
TRACE-Temporal-Parser/
│
├── data/
│   ├── raw/                # Original TRACE files
│   └── processed/          # Generated training pairs and data splits
│
├── notebooks/              # Exploratory analysis and experimentation
│
├── src/
│   ├── parser/             # Temporal parser implementation
│   ├── timeline/           # Chronological retrieval system
│   └── pipeline/           # End-to-end system and agent integration
│
├── models/                 # Saved model checkpoints
│
├── results/                # Evaluation scores, tables, and outputs
│
├── tests/                  # Unit tests
│
├── docs/                   # Project documentation and decisions
│   └── decisions.md        # Record of implementation decisions
│
├── requirements.txt        # Python dependencies
└── README.md
```

## 6. Installation and Setup

### Requirements

- Python
- pip

### Installation

Clone the repository and navigate to the project directory.

Install the required dependencies:

```bash
pip install -r requirements.txt
```

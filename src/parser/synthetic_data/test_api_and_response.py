"""Test the Gemini API by rephrasing sample questions in a single request.

Run from the project root:
    python src/parser/synthetic_data/test_api_and_response.py

Default ("Minimal") reasoning tokens used.
"""

import json
import os
import random
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from datetime import datetime

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "data" / "processed" / "train.jsonl"
LOG_PATH = ROOT / "src" / "parser" / "synthetic_data" / "gemini_api_test_log.jsonl"
MODEL = "gemini-3.5-flash-lite"
N_SAMPLES = 55
SEED = 16

METRICS = [
    "reliability",
    "generality",
    "temporal_reasoning",
    "temporal_hop_forward",
    "temporal_hop_backward",
]

PROMPT_TEMPLATE = (
    "Rephrase each prompt below and return a matching numbered list.\n"
    "1. Preserve ALL essential information: the exact subject name, "
    "date, relation/action meaning, and temporal direction.\n"
    "2. Use noticeably different wording from the original template while "
    "staying faithful to the meaning.\n"
    "3. Do not to reuse the same words for temporal direction in all the future/past related prompts (e.g., subsequent, prior, preceding).\n"
    "4. For some of the prompts only, express the date verbally.\n\n"
    "Prompts:\n"
    "{questions}"
)


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit(f"GEMINI_API_KEY not found in {ROOT / '.env'}")

    with open(DATA_PATH, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f]

    rng = random.Random(SEED)
    by_metric = {m: [r for r in rows if r["metric"] == m] for m in METRICS}
    for bucket in by_metric.values():
        rng.shuffle(bucket)
    samples = [
        by_metric[METRICS[i % len(METRICS)]][i // len(METRICS)]
        for i in range(N_SAMPLES)
    ]

    numbered_questions = "\n".join(
        f"{i}. {' '.join(row['input'].split())}"
        for i, row in enumerate(samples, start=1)
    )
    prompt = PROMPT_TEMPLATE.format(questions=numbered_questions)

    config = types.GenerateContentConfig(temperature=0.7)
    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=config,
        )

    print("Original prompts:")
    for i, row in enumerate(samples, start=1):
        print(f"  {i}. [{row['metric']} | {row['query_type']}] {' '.join(row['input'].split())}")

    print("\nGemini response:")
    print((response.text or "").strip())

    usage = response.usage_metadata
    if usage:
        print(
            f"\nTokens: in={usage.prompt_token_count}, "
            f"out={usage.candidates_token_count}, "
            f"thoughts={usage.thoughts_token_count or 0}, "
            f"total={usage.total_token_count}"
        )
    record = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "model": MODEL,
        "seed": SEED,
        "n_samples": N_SAMPLES,
        "prompt": prompt,
        "response": (response.text or "").strip(),
        "tokens": {
            "in": usage.prompt_token_count,
            "out": usage.candidates_token_count,
            "thoughts": usage.thoughts_token_count or 0,
            "total": usage.total_token_count,
        } if usage else None,
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Logged to {LOG_PATH}")


if __name__ == "__main__":
    main()

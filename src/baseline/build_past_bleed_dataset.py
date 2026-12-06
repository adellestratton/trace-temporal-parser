"""Build a small baseline dataset of UPDATE + History (past) prompts and labels.

Run from the project root:
    python src/baseline/build_past_bleed_dataset.py
"""
import json
import random
from pathlib import Path

BENCHMARK_FILE = Path('data/raw/trace_repo/dataset/llama/tke_benchmark_modify.json')
SPLITS_FILE = Path('data/processed/splits.json')
OUT_FILE = Path('data/processed/baseline/past_bleed_prompts.jsonl')
NUM_SAMPLES = 500
SEED = 42


def main():
    with open(BENCHMARK_FILE, encoding='utf-8') as f:
        benchmark = json.load(f)
    with open(SPLITS_FILE, encoding='utf-8') as f:
        splits = json.load(f)

    test_items = [
        inst for inst in benchmark
        if splits[f"{inst['subject']} || {inst['relation']}"] == 'test'
    ]
    sample = random.Random(SEED).sample(test_items, NUM_SAMPLES)

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_FILE, 'w', encoding='utf-8') as f:
        for inst in sample:
            rel_prompt = inst['metrics']['reliability']['prompt'].strip()
            counterfactual = f"{rel_prompt} {inst['new_object'].strip()}"
            past_prompt = inst['metrics']['history_locality']['prompt'].strip()
            row = {
                'prompt': f'UPDATE: {counterfactual}. {past_prompt}',
                'label': inst['metrics']['history_locality']['target'].strip(),
            }
            f.write(json.dumps(row, ensure_ascii=False) + '\n')

    print(f'Saved {len(sample)} rows to {OUT_FILE}')


if __name__ == '__main__':
    main()

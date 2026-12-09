"""Baseline B2: the majority parser

WHAT IT IS
----------
The simplest possible "parser": it does not read the question at all. For each of
the four fields of the note card (type, subject, relation, date) it finds the value
that appears MOST OFTEN in the training data, and then predicts that same note card
for every question.

WHY WE NEED IT
--------------
It is the FLOOR. Any real parser must beat it by a wide margin. It also shows how
uneven the data is: if one value is very common (e.g. one query type covers 57% of
pairs), a lazy model can get that field "right" more than half the time while
understanding nothing. Reporting B2 next to T5 makes that visible.

WHAT IT WRITES
--------------
For each gold file you give it:
    results/preds/b2_<name>.jsonl     one line per pair: {"pair_id": ..., "prediction": "..."}
    results/metrics/b2_<name>.json    the scores, computed with evaluate.py
and it prints the evaluate.py report.

HOW TO RUN (from the project root)
----------------------------------
    python src/baseline/b2_majority.py                      # validation (the default)
    python src/baseline/b2_majority.py --gold data/processed/val.jsonl \
        data/processed/heldout_wording/wording_test_regarding.jsonl

Model choices are made on validation only. B2 has nothing to tune, but keep to the
rule anyway: score test.jsonl and the stress set once, at the end, with every model.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

# --- make the parser's shared code importable no matter where we run from ---
# This file is src/baseline/b2_majority.py, so the project root is two folders up,
# and target_format.py / evaluate.py live in src/parser/.
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / 'src' / 'parser'))
from target_format import FIELDS, make_target, parse_target  # noqa: E402
import evaluate  # noqa: E402  (our scoring script, reused so the numbers match exactly)

TRAIN = ROOT / 'data' / 'processed' / 'train.jsonl'
PRED_DIR = ROOT / 'results' / 'preds'
METRIC_DIR = ROOT / 'results' / 'metrics'


def majority_card(train_rows):
    """Find the most common value of each field in training; build ONE note card.

    Each field is counted on its own, so the card can combine values that never
    appear together in the data (e.g. a subject with a relation it never has).
    That is fine: B2 is meant to be the dumbest reasonable guess.

    Ties: Counter.most_common keeps the value it saw first, so the result is the
    same on every run.
    """
    counts = {f: Counter() for f in FIELDS}
    for row in train_rows:
        card = parse_target(row['target'])   # dict with type, subject, relation, date
        for f in FIELDS:
            counts[f][card[f]] += 1

    n = len(train_rows)
    best = {}
    print(f'Most common value per field in training ({n} pairs):')
    for f in FIELDS:
        value, k = counts[f].most_common(1)[0]
        best[f] = value
        print(f'  {f:8s}: {value!r:50s} {k:6d} pairs ({100 * k / n:.1f}%)')

    # make_target expects the relation as the raw label (underscores), which is
    # exactly what parse_target gave back, so the card is built the same way as
    # every gold target.
    return make_target(best['type'], best['subject'], best['relation'], best['date'])


def main():
    ap = argparse.ArgumentParser(description='Baseline B2: predict the majority note card.')
    ap.add_argument('--gold', nargs='+', default=[str(ROOT / 'data' / 'processed' / 'val.jsonl')],
                    help='one or more gold .jsonl files to predict for (default: val.jsonl)')
    args = ap.parse_args()

    card = majority_card(evaluate.load_jsonl(TRAIN))
    print(f'\nB2 predicts this note card for every question:\n  {card}\n')

    PRED_DIR.mkdir(parents=True, exist_ok=True)
    METRIC_DIR.mkdir(parents=True, exist_ok=True)

    for gold_path in map(Path, args.gold):
        gold_rows = evaluate.load_jsonl(gold_path)
        name = gold_path.stem                          # e.g. "val", "wording_test_regarding"
        pred_path = PRED_DIR / f'b2_{name}.jsonl'
        metric_path = METRIC_DIR / f'b2_{name}.json'

        # 1. write the predictions file: the same card for every pair
        with open(pred_path, 'w', encoding='utf-8') as f:
            for row in gold_rows:
                f.write(json.dumps({'pair_id': row['pair_id'], 'prediction': card},
                                   ensure_ascii=False) + '\n')

        # 2. score it with evaluate.py, exactly as any other model will be scored
        preds = evaluate.load_predictions(pred_path)
        metrics, _ = evaluate.evaluate(gold_rows, preds)
        print('=' * 78)
        evaluate.print_report(metrics, gold_path.relative_to(ROOT) if gold_path.is_absolute() else gold_path,
                              pred_path.relative_to(ROOT))

        # 3. save the numbers for the results table
        with open(metric_path, 'w', encoding='utf-8') as f:
            json.dump({'method': 'B2 majority', 'gold': str(gold_path), 'pred': str(pred_path),
                       'card': card, **metrics}, f, indent=2, ensure_ascii=False)
        print(f'\nSaved predictions to {pred_path.relative_to(ROOT)}')
        print(f'Saved numbers to     {metric_path.relative_to(ROOT)}\n')


if __name__ == '__main__':
    main()
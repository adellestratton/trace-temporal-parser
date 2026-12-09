"""Score parser predictions against gold note cards.

ONE scoring script for every experiment (B2, B3, T5, the alternative model, the stress
set and the held-out wording test), so every number in the report is computed the same way.

WHAT IT MEASURES (parser predictions)
-------------------------------------
* Exact match   : the whole predicted note card equals the gold one.
* Per-field     : type, subject, relation and date, each scored separately after
                  reading both strings with parse_target(). A prediction that
                  parse_target() cannot read counts as wrong on EVERY field.
* Invalid rate  : the share of predictions parse_target() cannot read.
* Breakdowns    : by query type, case type (Soft/Hard), metric, relation, and by
                  tag (stress set), whenever the gold file has that information.
* Error types   : among wrong predictions, how many were malformed, and how many
                  had the wrong subject / date / relation / type. Each points to a
                  different fix (tutorial Step 5, item 10).

It also contains TRACE's own answer-scoring rule (for end-to-end answers in Step 8),
copied from TRACE's tke_benchmark/evaluate_metrics.py, plus our stricter version.

FILE FORMATS
------------
Gold file        : any of our .jsonl files (val.jsonl, test.jsonl, stress_set.jsonl,
                   heldout_wording/*.jsonl). Needs "pair_id" and "target" on each line.
Predictions file : .jsonl, one line per pair:  {"pair_id": 17, "prediction": "type: ... "}

HOW TO RUN (from the project root)
----------------------------------
    # score a predictions file
    python src/parser/evaluate.py --gold data/processed/val.jsonl --pred results/preds/b2_val.jsonl

    # same, also save the numbers to a JSON file and show 10 wrong examples
    python src/parser/evaluate.py --gold data/processed/val.jsonl --pred results/preds/b2_val.jsonl \
        --out results/metrics/b2_val.json --show-errors 10

    # test the script itself (run this once after any change to this file)
    python src/parser/evaluate.py --self-test
"""

import argparse
import json
import string
import sys
from collections import defaultdict
from pathlib import Path

# --- make "from target_format import ..." work no matter where we run from ---
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from target_format import FIELDS, parse_target  # noqa: E402  (import after path fix)

ROOT = HERE.parent.parent

# Breakdown columns we look for in the gold file. Any that are missing are skipped
# (e.g. the stress set has no case_type; TRACE files have no tags).
GROUP_KEYS = ['query_type', 'case_type', 'metric']


# =============================================================================
# 1. Reading files
# =============================================================================

def load_jsonl(path):
    """Read a .jsonl file (one JSON object per line) into a list of dicts."""
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def load_predictions(path):
    """Read a predictions file into a dict: pair_id (as text) -> predicted string.

    pair_ids are stored as text so that 17 and "17" match, and so the stress set's
    ids ("stress_01") work the same way as TRACE's numbers.
    """
    preds = {}
    for n, row in enumerate(load_jsonl(path), start=1):
        if 'pair_id' not in row or 'prediction' not in row:
            sys.exit(f'ERROR: line {n} of {path} needs "pair_id" and "prediction"')
        key = str(row['pair_id'])
        if key in preds:
            sys.exit(f'ERROR: pair_id {key} appears twice in {path}')
        preds[key] = row['prediction'] if row['prediction'] is not None else ''
    return preds


# =============================================================================
# 2. Scoring ONE prediction
# =============================================================================

def score_one(gold_target, prediction):
    """Compare one prediction with its gold note card.

    Returns a dict of 0/1 scores:
        exact    1 if the whole string matches (ignoring spaces at the very
                 start/end, which some decoders add)
        valid    1 if parse_target() can read the prediction
        type, subject, relation, date   1 if that field matches
    """
    gold = parse_target(gold_target)
    if gold is None:
        # The gold file itself is broken: stop, because every score would be wrong.
        sys.exit(f'ERROR: gold target cannot be parsed: {gold_target!r}')

    pred = parse_target(prediction.strip())
    scores = {
        'exact': int(prediction.strip() == gold_target.strip()),
        'valid': int(pred is not None),
    }
    for field in FIELDS:
        # An unreadable prediction is wrong on every field.
        scores[field] = int(pred is not None and pred[field] == gold[field])
    return scores


# =============================================================================
# 3. Scoring a whole file
# =============================================================================

def _empty_bucket():
    """A running total for one group (e.g. all next_after pairs)."""
    return {'n': 0, 'exact': 0, 'valid': 0, **{f: 0 for f in FIELDS}}


def _add(bucket, scores):
    bucket['n'] += 1
    for k, v in scores.items():
        bucket[k] += v


def _rates(bucket):
    """Turn counts into rates between 0 and 1, plus the invalid rate."""
    n = bucket['n']
    out = {'n': n}
    for k in ['exact', *FIELDS]:
        out[k] = bucket[k] / n if n else 0.0
    out['invalid'] = 1 - bucket['valid'] / n if n else 0.0
    return out


def evaluate(gold_rows, preds):
    """Score every gold pair. Returns (metrics dict, list of wrong examples).

    A gold pair with NO prediction counts as an invalid (wrong) prediction, so a
    model that skips hard examples cannot look better than it is.
    """
    overall = _empty_bucket()
    groups = defaultdict(lambda: defaultdict(_empty_bucket))   # groups[key][value]
    errors = {'malformed': 0, **{f'wrong_{f}': 0 for f in FIELDS}}
    wrong_examples = []
    missing = 0

    for row in gold_rows:
        key = str(row['pair_id'])
        if key in preds:
            prediction = preds[key]
        else:
            prediction, missing = '', missing + 1

        scores = score_one(row['target'], prediction)
        _add(overall, scores)

        # breakdowns that exist as columns in the gold file
        for gk in GROUP_KEYS:
            if gk in row:
                _add(groups[gk][row[gk]], scores)
        # relation: read from the gold target, so it works for every file
        _add(groups['relation'][parse_target(row['target'])['relation']], scores)
        # tags (stress set): one question can have several tags
        for tag in row.get('tags', []):
            _add(groups['tag'][tag], scores)

        # error types, only for wrong predictions
        if not scores['exact']:
            if not scores['valid']:
                errors['malformed'] += 1
            else:
                for f in FIELDS:
                    if not scores[f]:
                        errors[f'wrong_{f}'] += 1
            wrong_examples.append({'pair_id': row['pair_id'], 'input': row.get('input', ''),
                                   'gold': row['target'], 'prediction': prediction})

    extra = len(set(preds) - {str(r['pair_id']) for r in gold_rows})
    metrics = {
        'overall': _rates(overall),
        'breakdowns': {gk: {v: _rates(b) for v, b in sorted(vals.items())}
                       for gk, vals in groups.items()},
        'error_types': errors,
        'missing_predictions': missing,
        'extra_predictions': extra,
    }
    return metrics, wrong_examples


# =============================================================================
# 4. Printing
# =============================================================================

def pct(x):
    return f'{100 * x:6.2f}%'


def print_report(metrics, gold_path, pred_path):
    o = metrics['overall']
    print(f'Gold       : {gold_path}')
    print(f'Predictions: {pred_path}')
    if metrics['missing_predictions']:
        print(f'WARNING: {metrics["missing_predictions"]} gold pairs have no prediction '
              f'(counted as invalid)')
    if metrics['extra_predictions']:
        print(f'WARNING: {metrics["extra_predictions"]} predictions have a pair_id not in '
              f'the gold file (ignored). Wrong file?')

    print(f'\n=== Overall ({o["n"]} pairs) ===')
    print(f'Exact match : {pct(o["exact"])}')
    for f in FIELDS:
        print(f'{f:12s}: {pct(o[f])}')
    print(f'Invalid rate: {pct(o["invalid"])}')

    print('\n=== Error types (among wrong predictions; one prediction can have several) ===')
    for k, v in metrics['error_types'].items():
        print(f'{k:16s}: {v}')

    # one table per breakdown; relations sorted worst-first so problems stand out
    for gk, table in metrics['breakdowns'].items():
        print(f'\n=== By {gk} ===')
        print(f'{"value":55s} {"n":>6s} {"exact":>8s} ' +
              ' '.join(f'{f:>8s}' for f in FIELDS) + f' {"invalid":>8s}')
        items = table.items()
        if gk == 'relation':
            items = sorted(items, key=lambda kv: kv[1]['exact'])
        for value, r in items:
            print(f'{str(value)[:55]:55s} {r["n"]:6d} {pct(r["exact"]):>8s} ' +
                  ' '.join(f'{pct(r[f]):>8s}' for f in FIELDS) + f' {pct(r["invalid"]):>8s}')


# =============================================================================
# 5. End-to-end ANSWER scoring (for Step 8; not used for parser predictions)
# =============================================================================

def normalize_answer(s):
    """TRACE's normalisation, copied from tke_benchmark/evaluate_metrics.py.

    Lowercase -> remove punctuation (plus a few special brackets) -> collapse spaces.
    """
    if not isinstance(s, str):
        if isinstance(s, list) and len(s) > 0:
            s = s[0]
        else:
            return ''
    exclude = set(string.punctuation)
    exclude.update(['【', '】', '「', '」', '《', '》'])
    s = ''.join(ch for ch in s.lower() if ch not in exclude)
    return ' '.join(s.split())


def trace_answer_score(answer, target):
    """TRACE's lenient rule: 1.0 if the cleaned target appears ANYWHERE in the
    cleaned answer. Report this for comparability with the paper.

    Note: it is plain text containment, so "South Sudan" counts as correct for
    "Sudan", and "Nigeria" for "Niger".
    """
    if not answer or not target:
        return 0.0
    return 1.0 if normalize_answer(target) in normalize_answer(answer) else 0.0


def strict_answer_score(answer, target):
    """Our headline rule: 1.0 only if the cleaned answer EQUALS the cleaned target."""
    if not answer or not target:
        return 0.0
    return 1.0 if normalize_answer(answer) == normalize_answer(target) else 0.0


# =============================================================================
# 6. Self-test: the script must give 100% on gold, and less on a damaged copy
# =============================================================================

def self_test(gold_path):
    """Check the script on known inputs. Stops with an AssertionError if anything is off."""
    gold_rows = load_jsonl(gold_path)
    print(f'Self-test on {gold_path} ({len(gold_rows)} pairs)')

    # --- Test A: gold as predictions must give exactly 100% everywhere ---
    perfect = {str(r['pair_id']): r['target'] for r in gold_rows}
    m, wrong = evaluate(gold_rows, perfect)
    o = m['overall']
    assert o['exact'] == 1.0 and o['invalid'] == 0.0, 'gold-as-prediction is not 100%'
    assert all(o[f] == 1.0 for f in FIELDS)
    assert not wrong and m['missing_predictions'] == 0
    print('  A. gold as predictions          -> 100% exact, 0% invalid      OK')

    # --- Test B: a deliberately damaged copy must score less, in known ways ---
    damaged, expect = dict(perfect), {'date': 0, 'malformed': 0, 'missing': 0}
    keys = list(perfect)
    for i, k in enumerate(keys):
        g = parse_target(perfect[k])
        if i % 10 == 0:            # every 10th: wrong date (still a valid card)
            damaged[k] = perfect[k].replace(g['date'], '1999-01-01')
            expect['date'] += 1
        elif i % 10 == 1:          # every 10th (offset 1): broken format
            damaged[k] = perfect[k].replace(' | ', ' ; ')
            expect['malformed'] += 1
        elif i % 10 == 2:          # every 10th (offset 2): prediction missing
            del damaged[k]
            expect['missing'] += 1
    m, _ = evaluate(gold_rows, damaged)
    o, n = m['overall'], len(gold_rows)
    assert o['exact'] < 1.0, 'damaged copy still scores 100%'
    # wrong dates hurt only the date field; malformed + missing hurt every field
    bad_all = expect['malformed'] + expect['missing']
    assert abs(o['date'] - (n - expect['date'] - bad_all) / n) < 1e-9
    assert abs(o['subject'] - (n - bad_all) / n) < 1e-9
    assert abs(o['invalid'] - bad_all / n) < 1e-9
    assert m['missing_predictions'] == expect['missing']
    assert m['error_types']['malformed'] == bad_all
    print(f'  B. damaged copy                 -> {pct(o["exact"]).strip()} exact, '
          f'{pct(o["invalid"]).strip()} invalid  OK (matches the damage exactly)')

    # --- Test C: spaces at the ends are ignored, anything else is not ---
    g = gold_rows[0]['target']
    assert score_one(g, '  ' + g + '\n')['exact'] == 1
    assert score_one(g, g.lower() if g != g.lower() else g + 'x')['exact'] == 0
    print('  C. surrounding spaces ignored, other changes counted        OK')

    # --- Test D: TRACE answer rule and our strict rule ---
    assert trace_answer_score('South Sudan', 'Sudan') == 1.0      # TRACE is lenient
    assert strict_answer_score('South Sudan', 'Sudan') == 0.0     # we are not
    assert trace_answer_score('The answer is Iran.', 'Iran') == 1.0
    assert strict_answer_score('iran ', 'Iran') == 1.0            # case/spaces ignored
    assert trace_answer_score('Iraq', 'Iran') == 0.0
    assert trace_answer_score('', 'Iran') == 0.0
    print('  D. TRACE (lenient) and strict answer rules                  OK')

    print('All self-tests passed.')


# =============================================================================
# 7. Command line
# =============================================================================

def main():
    ap = argparse.ArgumentParser(description='Score parser predictions against gold note cards.')
    ap.add_argument('--gold', help='gold .jsonl file (needs pair_id and target)')
    ap.add_argument('--pred', help='predictions .jsonl file (needs pair_id and prediction)')
    ap.add_argument('--out', help='optional: save all numbers to this JSON file')
    ap.add_argument('--show-errors', type=int, default=0, metavar='N',
                    help='print the first N wrong predictions')
    ap.add_argument('--self-test', action='store_true',
                    help='test this script (uses --gold, default data/processed/val.jsonl)')
    args = ap.parse_args()

    if args.self_test:
        self_test(args.gold or ROOT / 'data' / 'processed' / 'val.jsonl')
        return
    if not (args.gold and args.pred):
        ap.error('give --gold and --pred (or --self-test)')

    gold_rows = load_jsonl(args.gold)
    preds = load_predictions(args.pred)
    metrics, wrong = evaluate(gold_rows, preds)
    print_report(metrics, args.gold, args.pred)

    if args.show_errors:
        print(f'\n=== First {min(args.show_errors, len(wrong))} wrong predictions ===')
        for ex in wrong[:args.show_errors]:
            print(f'[{ex["pair_id"]}] {ex["input"]}\n   gold: {ex["gold"]}\n   pred: {ex["prediction"]}')

    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump({'gold': str(args.gold), 'pred': str(args.pred), **metrics},
                      f, indent=2, ensure_ascii=False)
        print(f'\nSaved numbers to {args.out}')


if __name__ == '__main__':
    main()
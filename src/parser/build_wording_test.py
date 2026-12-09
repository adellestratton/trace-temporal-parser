"""Build the held-out wording test.

WHAT THIS IS
------------
The generality metric is the only TRACE prompt that comes in several wordings
("styles"). Every generality prompt uses one of exactly three styles, which we can
tell apart by the opening words:

    style name        example (subject = S, date = D)
    ---------------   ----------------------------------------------------------
    specific_entity   "The specific entity associated with the <noun> of S on D was"
    regarding         "Regarding the <noun> involving S on D, the target was"
    on_date           "On D, the <noun> concerning S was directed at"

The test: train a second copy of the parser WITHOUT one style, then score it on
that style only. If it still parses those prompts correctly, it has learned to
generalise to wording it never saw. If it fails, it was memorising templates.

WHAT THIS SCRIPT WRITES (into data/processed/heldout_wording/)
--------------------------------------------------------------
    train_minus_<style>.jsonl     train.jsonl with the held-out style removed
                                  -> train the "variant" parser on this
    val_minus_<style>.jsonl       val.jsonl with the held-out style removed
                                  -> choose the variant's best epoch on this, so
                                     model selection never sees the held-out style
    wording_test_<style>.jsonl    test-split generality prompts IN the held-out
                                  style -> the unseen-wording score
    wording_control_<style>.jsonl test-split generality prompts in the OTHER two
                                  styles -> same chains, seen wording; the
                                  comparison point for the score above
    summary_<style>.json          the counts printed below

It never changes train.jsonl / val.jsonl / test.jsonl themselves.

HOW TO RUN (from the project root)
----------------------------------
    python src/parser/build_wording_test.py                  # holds out "regarding"
    python src/parser/build_wording_test.py --style on_date  # or pick another style

HOW TO READ THE RESULT
----------------------------------
Train the variant on train_minus, pick its checkpoint on val_minus, then compare
its exact match on wording_test vs wording_control. The gap between the two is
the cost of unseen wording. Both files hold the same test chains, so the only
difference between them is the wording.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PROCESSED = ROOT / 'data' / 'processed'
OUT_DIR = PROCESSED / 'heldout_wording'

# Opening words -> style name. Checked in this order; the first match wins.
STYLE_OPENINGS = [
    ('The specific entity', 'specific_entity'),
    ('Regarding the', 'regarding'),
    ('On ', 'on_date'),
]
STYLES = [name for _, name in STYLE_OPENINGS]


def label_style(prompt):
    """Return the style name of ONE generality prompt, judged by its opening words.

    Raises an error for an unknown opening, so a new style can never slip through
    unnoticed (the whole point is that we know exactly which wording is held out).
    """
    for opening, name in STYLE_OPENINGS:
        if prompt.startswith(opening):
            return name
    raise ValueError(f'Unknown generality style: {prompt[:60]!r}')


def pair_style(row):
    """Style of any pair: the style name for generality prompts, None for the rest.

    Only generality prompts have several wordings, so only they can be held out.
    The other six metrics are kept everywhere.
    """
    if row['metric'] != 'generality':
        return None
    return label_style(row['input'])


def load_jsonl(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def relation_of(row):
    """chain_id is "subject || relation"; return the relation part."""
    return row['chain_id'].split(' || ')[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--style', default='regarding', choices=STYLES,
                        help='which generality style to hold out (default: regarding)')
    held = parser.parse_args().style

    train = load_jsonl(PROCESSED / 'train.jsonl')
    val = load_jsonl(PROCESSED / 'val.jsonl')
    test = load_jsonl(PROCESSED / 'test.jsonl')

    # ---- check 1: every generality prompt in every split gets a known style ----
    # (label_style raises if not, which stops the script with a clear message)
    style_counts = {}
    for name, rows in [('train', train), ('val', val), ('test', test)]:
        style_counts[name] = dict(Counter(pair_style(r) for r in rows if r['metric'] == 'generality'))

    # ---- build the four files ----
    # "minus" files: drop ONLY the generality prompts of the held-out style
    train_minus = [r for r in train if pair_style(r) != held]
    val_minus = [r for r in val if pair_style(r) != held]
    # test files: generality prompts only, split by style
    test_gen = [r for r in test if r['metric'] == 'generality']
    wording_test = [r for r in test_gen if pair_style(r) == held]
    wording_control = [r for r in test_gen if pair_style(r) != held]

    # ---- check 2: the held-out style is really gone from training and validation ----
    assert not any(pair_style(r) == held for r in train_minus), 'held-out style leaked into train'
    assert not any(pair_style(r) == held for r in val_minus), 'held-out style leaked into val'

    # ---- check 3: nothing else was lost (counts add up exactly) ----
    assert len(train_minus) + style_counts['train'].get(held, 0) == len(train)
    assert len(val_minus) + style_counts['val'].get(held, 0) == len(val)
    assert len(wording_test) + len(wording_control) == len(test_gen)

    # ---- check 4: every relation can still be learned from train_minus ----
    rel_train = {relation_of(r) for r in train}
    rel_minus = {relation_of(r) for r in train_minus}
    assert rel_minus == rel_train, f'relations lost: {rel_train - rel_minus}'

    # ---- information (not an error): relations whose generality prompts in
    # train use ONLY the held-out style. For these, the variant sees no
    # generality prompt at all for that relation, so expect them to be hardest.
    gen_styles_per_rel = {}
    for r in train:
        if r['metric'] == 'generality':
            gen_styles_per_rel.setdefault(relation_of(r), set()).add(pair_style(r))
    only_held = sorted(rel for rel, s in gen_styles_per_rel.items() if s == {held})

    # ---- write ----
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_jsonl(OUT_DIR / f'train_minus_{held}.jsonl', train_minus)
    write_jsonl(OUT_DIR / f'val_minus_{held}.jsonl', val_minus)
    write_jsonl(OUT_DIR / f'wording_test_{held}.jsonl', wording_test)
    write_jsonl(OUT_DIR / f'wording_control_{held}.jsonl', wording_control)

    summary = {
        'held_out_style': held,
        'generality_style_counts': style_counts,
        'train_pairs': {'before': len(train), 'after': len(train_minus)},
        'val_pairs': {'before': len(val), 'after': len(val_minus)},
        'wording_test_pairs': len(wording_test),
        'wording_control_pairs': len(wording_control),
        'test_chains_in_wording_test': len({r['chain_id'] for r in wording_test}),
        'relations_in_wording_test': len({relation_of(r) for r in wording_test}),
        'relations_with_only_held_out_style_in_train': only_held,
    }
    with open(OUT_DIR / f'summary_{held}.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)

    # ---- print (paste this into docs/decisions.md) ----
    print(f'Held-out generality style: {held}')
    for split, counts in style_counts.items():
        print(f'  {split:5s} generality styles: {counts}')
    print(f'train: {len(train)} -> {len(train_minus)} pairs (removed {len(train) - len(train_minus)})')
    print(f'val  : {len(val)} -> {len(val_minus)} pairs (removed {len(val) - len(val_minus)})')
    print(f'wording_test   : {len(wording_test)} test pairs in the held-out style '
          f'({summary["test_chains_in_wording_test"]} chains, '
          f'{summary["relations_in_wording_test"]} relations)')
    print(f'wording_control: {len(wording_control)} test pairs in the other two styles')
    print(f'Relations whose train generality prompts use only this style: {only_held or "none"}')
    print(f'All checks passed. Files written to {OUT_DIR.relative_to(ROOT)}/')


if __name__ == '__main__':
    try:
        main()
    except (AssertionError, ValueError) as e:
        sys.exit(f'ERROR: {e}')
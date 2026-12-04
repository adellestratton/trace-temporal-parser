"""Build parser training data from the TRACE Llama "Modify" benchmark.

Run from the project root:
    python src/parser/build_dataset.py

Reads (data/raw/trace_repo/dataset/llama/):
    tke_benchmark_modify.json     the 7 prompts per instance, with expected answers
    tke_test_cases_modify.json    the edit record for each instance

Writes (data/processed/):
    all_pairs.jsonl   every (question, structured query) pair, with its split
    train.jsonl, val.jsonl, test.jsonl
    instances.jsonl   one row per instance: edit + gold answers (for end-to-end evaluation)
    splits.json       chain -> split
    relations.json    the raw relation labels
"""
import json
import random
import re
from collections import Counter
from pathlib import Path

from target_format import make_target, parse_target

SRC = Path('data/raw/trace_repo/dataset/llama')
OUT = Path('data/processed')
SEED = 42
TRAIN_FRAC, VAL_FRAC = 0.70, 0.10  #the remaining 20% is the test split

#which kind of timeline lookup each of the seven TRACE metrics needs.
METRIC_TO_TYPE = {
    'reliability': 'fact_at_date',
    'generality': 'fact_at_date',
    'history_locality': 'fact_at_date',
    'future_locality': 'fact_at_date',
    'temporal_reasoning': 'next_after',
    'temporal_hop_forward': 'next_after',
    'temporal_hop_backward': 'previous_before',
}
DATE_RE = re.compile(r'\d{4}-\d{2}-\d{2}')


def load(name):
    with open(SRC / name, encoding='utf-8') as f:
        return json.load(f)


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def build_pairs():
    cases = load('tke_test_cases_modify.json')
    post = load('tke_benchmark_modify.json')
    assert len(cases) == len(post), 'the two files have different lengths'

    pairs, instances = [], []
    for i, (case, inst) in enumerate(zip(cases, post)):
        assert case['subject'] == inst['subject'], f'row {i}: subject mismatch'
        assert case['relation'] == inst['relation'], f'row {i}: relation mismatch'
        assert case['edit_time'] == inst['edit_target_date'], f'row {i}: date mismatch'

        chain_id = inst['subject'] + ' || ' + inst['relation']
        instances.append({
            'instance_id': i,
            'chain_id': chain_id,
            'subject': inst['subject'],
            'relation': inst['relation'],
            'edit_time': case['edit_time'],
            'original_object': case['original_object'],
            'counterfactual_object': case['counterfactual_object'],
            'case_type': inst['case_type'],
            'targets': {m: inst['metrics'][m]['target'] for m in METRIC_TO_TYPE},
        })

        for metric, query_type in METRIC_TO_TYPE.items():
            prompt = inst['metrics'][metric]['prompt'].strip()
            dates = DATE_RE.findall(prompt)
            assert len(dates) == 1, f'row {i} {metric}: expected 1 date, found {dates}'
            assert inst['subject'] in prompt, f'row {i} {metric}: subject not in prompt'

            target = make_target(query_type, inst['subject'], inst['relation'], dates[0])
            expected = {
                'type': query_type,
                'subject': inst['subject'],
                'relation': inst['relation'],
                'date': dates[0],
            }
            assert parse_target(target) == expected, f'row {i} {metric}: round trip failed'

            pairs.append({
                'pair_id': len(pairs),
                'instance_id': i,
                'chain_id': chain_id,
                'case_type': inst['case_type'],
                'metric': metric,
                'query_type': query_type,
                'input': prompt,
                'target': target,
            })
    return pairs, instances


def split_by_chain(instances):
    """Assign whole chains to train/val/test so no chain is shared between splits.

    Chains are first grouped by whether they contain any Hard instance, and each group is
    split 70/10/20 separately (by instance count), so Hard cases are spread over all splits.
    Afterwards, any relation that is missing from train gets one chain moved into train.
    """
    size, hard, relation = Counter(), Counter(), {}
    for inst in instances:
        c = inst['chain_id']
        size[c] += 1
        hard[c] += 1 if inst['case_type'] == 'Hard' else 0
        relation[c] = inst['relation']

    rng = random.Random(SEED)
    assignment = {}
    for has_hard in (True, False):
        chains = sorted(c for c in size if (hard[c] > 0) == has_hard)
        rng.shuffle(chains)
        total = sum(size[c] for c in chains)
        counts = {'train': 0, 'val': 0, 'test': 0}
        for c in chains:
            if counts['train'] < TRAIN_FRAC * total:
                split = 'train'
            elif counts['val'] < VAL_FRAC * total:
                split = 'val'
            else:
                split = 'test'
            assignment[c] = split
            counts[split] += size[c]

    #rvery relation must be seen in training, otherwise the parser cannot learn its label
    train_relations = {relation[c] for c, s in assignment.items() if s == 'train'}
    for rel in sorted({relation[c] for c in size} - train_relations):
        candidates = sorted((c for c in size if relation[c] == rel), key=lambda c: size[c])
        assignment[candidates[0]] = 'train'
        print('Moved a chain into train so that relation is covered:', candidates[0])
    return assignment


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    pairs, instances = build_pairs()
    assignment = split_by_chain(instances)
    for row in pairs:
        row['split'] = assignment[row['chain_id']]
    for row in instances:
        row['split'] = assignment[row['chain_id']]

    by_split = {s: [p for p in pairs if p['split'] == s] for s in ('train', 'val', 'test')}

    #check 1: no chain appears in more than one split
    chain_sets = {s: {p['chain_id'] for p in rows} for s, rows in by_split.items()}
    assert not (chain_sets['train'] & chain_sets['val']), 'chain overlap: train/val'
    assert not (chain_sets['train'] & chain_sets['test']), 'chain overlap: train/test'
    assert not (chain_sets['val'] & chain_sets['test']), 'chain overlap: val/test'

    write_jsonl(OUT / 'all_pairs.jsonl', pairs)
    for split, rows in by_split.items():
        write_jsonl(OUT / f'{split}.jsonl', rows)
    write_jsonl(OUT / 'instances.jsonl', instances)
    with open(OUT / 'splits.json', 'w', encoding='utf-8') as f:
        json.dump(assignment, f, indent=2, ensure_ascii=False)
    relations = sorted({inst['relation'] for inst in instances})
    with open(OUT / 'relations.json', 'w', encoding='utf-8') as f:
        json.dump(relations, f, indent=2, ensure_ascii=False)

    #summary
    print(f'Instances: {len(instances)}   Pairs: {len(pairs)}   Chains: {len(assignment)}')
    for split, rows in by_split.items():
        print(f'\n[{split}] pairs={len(rows)}  chains={len(chain_sets[split])}')
        print('  query types:', dict(Counter(r['query_type'] for r in rows)))
        print('  case types :', dict(Counter(r['case_type'] for r in rows)))
        print('  Hard instances:', sum(1 for r in rows if r['case_type'] == 'Hard') // 7)

    train_relations = {p['target'].split(' | ')[2] for p in by_split['train']}
    for split in ('val', 'test'):
        unseen = {p['target'].split(' | ')[2] for p in by_split[split]} - train_relations
        print(f'\nRelations in {split} never seen in train: {len(unseen)}', sorted(unseen))

    non_ascii = {s for s in {i['subject'] for i in instances} if not s.isascii()}
    print(f'Subjects with non-ASCII characters: {len(non_ascii)}', sorted(non_ascii))

    print('\nExample pairs:')
    for row in pairs[:3]:
        print('  INPUT :', row['input'].replace('\n', ' / '))
        print('  TARGET:', row['target'])
    print('\nDone. Files written to', OUT)


if __name__ == '__main__':
    main()
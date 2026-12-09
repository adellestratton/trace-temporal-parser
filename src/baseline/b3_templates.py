"""Baseline B3: the template-matching (rule-based) parser.

WHAT IT IS
----------
TRACE writes its questions from fixed sentence patterns. B3 learns those patterns
from the training data and then fills in the blanks for new questions with regular
expressions. No neural network, no training in the machine-learning sense.

HOW IT WORKS, STEP BY STEP
--------------------------
1. LEARN TEMPLATES from every training prompt. In
       "On 2010-11-21, UN Security Council imposed an embargo, boycott, or sanctions against"
   we know the subject and date from the gold note card, so we replace them with
   slots:
       "On {D}, {S} imposed an embargo, boycott, or sanctions against"
   Prompts for the "next"/"previous" questions also name a second entity (the
   object), e.g. "Following the activity involving Iran on ...". Every entity name
   seen in training is replaced with an object slot {O}. Each template remembers
   which relation and query type it came from.
2. MATCH a new prompt against every template with a regular expression. The {S}
   slot captures the subject, {D} the date, {O} anything (the object is not needed).
   The template gives the relation and query type. -> source "template"
3. FALL BACK when no template matches (e.g. a hand-written stress question). The
   rules are deliberately simple and use only what was seen in training:
     - date      : an ISO date, or a date written in words ("12 June 2015",
                   "June 27th, 2007", "the sixth of March, 2008")
     - type      : cue words ("after", "next", "following" -> next_after;
                   "before", "prior", "previous", "last" -> previous_before;
                   otherwise fact_at_date)
     - subject   : the longest training subject name found in the text
     - relation  : the relation whose training wording shares the most words
                   with the question
   -> source "fallback"

WHAT TO EXPECT
--------------
Near-perfect on TRACE-style text (validation, test), because the wording is fixed.
Poor on the stress set and on a held-out wording style, because no template matches
and the fallback rules are crude. That contrast is a key finding for the report.

WHAT IT WRITES
--------------
For each gold file:
    results/preds/b3_<name>.jsonl     {"pair_id", "prediction", "source"} per line
                                      ("source" = template or fallback; evaluate.py ignores it)
    results/metrics/b3_<name>.json    the scores from evaluate.py, plus the template match rate

HOW TO RUN (from the project root)
----------------------------------
    python src/baseline/b3_templates.py                       # validation (the default)
    python src/baseline/b3_templates.py --gold data/processed/heldout_wording/wording_test_regarding.jsonl
    python src/baseline/b3_templates.py --train data/processed/heldout_wording/train_minus_regarding.jsonl \
        --tag minus_regarding --gold data/processed/heldout_wording/wording_test_regarding.jsonl

The last command is the FAIR held-out wording test: B3 learns templates only from
training data WITHOUT the "Regarding..." style, so it has never seen that wording.
(With the normal train.jsonl, B3 has seen "Regarding..." templates for other chains.)
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# --- make the parser's shared code importable no matter where we run from ---
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / 'src' / 'parser'))
from target_format import make_target, parse_target  # noqa: E402
import evaluate  # noqa: E402  (our scoring script, reused so the numbers match exactly)

PROCESSED = ROOT / 'data' / 'processed'
PRED_DIR = ROOT / 'results' / 'preds'
METRIC_DIR = ROOT / 'results' / 'metrics'

ISO_DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july',
          'august', 'september', 'october', 'november', 'december']
# day numbers written as words, for dates like "the sixth of March, 2008"
DAY_WORDS = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth',
             'ninth', 'tenth', 'eleventh', 'twelfth', 'thirteenth', 'fourteenth', 'fifteenth',
             'sixteenth', 'seventeenth', 'eighteenth', 'nineteenth', 'twentieth',
             'twenty-first', 'twenty-second', 'twenty-third', 'twenty-fourth', 'twenty-fifth',
             'twenty-sixth', 'twenty-seventh', 'twenty-eighth', 'twenty-ninth', 'thirtieth',
             'thirty-first']
# common words that say nothing about the relation (ignored when comparing wording)
STOPWORDS = set('''a an the of on in at to by for with from and or who whom what which where
did does do was were is are be been that this these those it its their his her they he she
date entity next previous before after following prior last most recently question answer
target specific associated regarding involving concerning directed than then when'''.split())


# =============================================================================
# 1. Learning templates from training prompts
# =============================================================================

def load_entities():
    """Every entity name in the TRAINING instances (subjects and objects).

    Used only to find the object inside training prompts, so the object can be
    turned into a slot. Only training instances are used, so nothing from
    validation or test leaks into the templates.
    """
    names = set()
    with open(PROCESSED / 'instances.jsonl', encoding='utf-8') as f:
        for line in f:
            x = json.loads(line)
            if x['split'] == 'train':
                names |= {x['subject'], x['original_object'], x['counterfactual_object']}
    # longest first, so "South Sudan" is replaced before "Sudan"
    return sorted(names, key=len, reverse=True)


def make_template(prompt, subject, date, entities):
    """Turn one training prompt into a template string with {S}, {D} and {O} slots.

    Works on a list of pieces: plain text pieces can still be searched, slot pieces
    cannot, so a name inside an already-replaced slot is never replaced again.
    """
    pieces = [prompt]

    def replace_all(word, slot):
        nonlocal pieces
        out = []
        for piece in pieces:
            if piece in ('{S}', '{D}', '{O}'):        # already a slot: keep as is
                out.append(piece)
                continue
            parts = piece.split(word)
            for i, part in enumerate(parts):
                if i:
                    out.append(slot)
                if part:
                    out.append(part)
        pieces = out

    replace_all(date, '{D}')
    replace_all(subject, '{S}')
    for name in entities:                             # every other known entity -> object slot
        if name != subject:
            replace_all(name, '{O}')
    return ''.join(pieces)


def template_regex(template):
    """Turn a template string into a compiled regular expression.

    Literal text is escaped (so "(" and "." mean themselves). The first {S}
    captures the subject; any later {S} must be the same text (a back-reference).
    """
    out, seen_subject = [], False
    for token in re.split(r'(\{S\}|\{D\}|\{O\})', template):
        if token == '{S}':
            out.append('(?P=subject)' if seen_subject else '(?P<subject>.+?)')
            seen_subject = True
        elif token == '{D}':
            out.append(r'(?P<date>\d{4}-\d{2}-\d{2})')
        elif token == '{O}':
            out.append('.+?')
        else:
            out.append(re.escape(token))
    return re.compile(''.join(out), re.DOTALL)


def learn_templates(train_rows, entities):
    """Build every template from the training rows.

    Returns a list of (template string, compiled regex, relation, query type),
    sorted so that templates with the most fixed text are tried first: a more
    specific template is the safer match when two could fit.
    """
    votes = defaultdict(Counter)            # template -> Counter of (relation, type)
    for row in train_rows:
        card = parse_target(row['target'])
        t = make_template(row['input'].strip(), card['subject'], card['date'], entities)
        votes[t][(card['relation'], card['type'])] += 1

    templates = []
    for t, counter in votes.items():
        (relation, qtype), _ = counter.most_common(1)[0]   # if a template is ambiguous, take its majority
        templates.append((t, template_regex(t), relation, qtype))
    fixed_text = lambda t: len(re.sub(r'\{[SDO]\}', '', t))
    templates.sort(key=lambda x: fixed_text(x[0]), reverse=True)
    return templates


# =============================================================================
# 2. Fallback rules (used when no template matches)
# =============================================================================

def find_date(text):
    """Find one date in the text: ISO first, then dates written in words."""
    m = ISO_DATE.search(text)
    if m:
        return m.group()
    low = text.lower()
    month_pat = '|'.join(MONTHS)
    day_pat = r'(\d{1,2})(?:st|nd|rd|th)?|(' + '|'.join(sorted(DAY_WORDS, key=len, reverse=True)) + ')'
    patterns = [
        # "12 June 2015", "the 14th of April 2009", "the sixth of March, 2008"
        rf'(?:the\s+)?(?:{day_pat})\s+(?:of\s+)?({month_pat}),?\s+(\d{{4}})',
        # "June 27th, 2007", "December 13, 2008"
        rf'({month_pat})\s+(?:the\s+)?(?:{day_pat}),?\s+(\d{{4}})',
    ]
    for i, pat in enumerate(patterns):
        m = re.search(pat, low)
        if not m:
            continue
        g = m.groups()
        if i == 0:
            day_num, day_word, month, year = g
        else:
            month, day_num, day_word, year = g
        day = int(day_num) if day_num else DAY_WORDS.index(day_word) + 1
        return f'{year}-{MONTHS.index(month) + 1:02d}-{day:02d}'
    return '1900-01-01'   # no date found: a valid but certainly wrong date


def find_type(text):
    """Guess the query type from cue words."""
    low = ' ' + re.sub(r'[^a-z]+', ' ', text.lower()) + ' '
    if any(f' {w} ' in low for w in ['before', 'prior', 'previous', 'previously', 'last', 'recently']):
        return 'previous_before'
    if any(f' {w} ' in low for w in ['after', 'next', 'following', 'subsequent', 'subsequently']):
        return 'next_after'
    return 'fact_at_date'


def content_words(text):
    return {w for w in re.findall(r'[a-z]+', text.lower()) if w not in STOPWORDS and len(w) > 2}


class Fallback:
    """Lexicons built from training: subject names, and the words used per relation."""

    def __init__(self, train_rows, templates):
        self.subjects = sorted({parse_target(r['target'])['subject'] for r in train_rows},
                               key=len, reverse=True)
        self.relation_words = defaultdict(set)
        for t, _, relation, _ in templates:
            self.relation_words[relation] |= content_words(re.sub(r'\{[SDO]\}', ' ', t))
        self.relation_counts = Counter(parse_target(r['target'])['relation'] for r in train_rows)

    def subject(self, text):
        for name in self.subjects:          # longest name first
            if name in text:
                return name
        return 'UNKNOWN'

    def relation(self, text):
        words = content_words(text)
        # score = shared words; ties broken by how common the relation is in training
        return max(self.relation_words,
                   key=lambda r: (len(words & self.relation_words[r]), self.relation_counts[r]))


# =============================================================================
# 3. Predicting
# =============================================================================

def predict(text, templates, fallback):
    """Return (note card, source) for one question."""
    text = text.strip()
    for _, regex, relation, qtype in templates:
        m = regex.fullmatch(text)
        if m:
            return make_target(qtype, m.group('subject'), relation, m.group('date')), 'template'
    card = make_target(find_type(text), fallback.subject(text), fallback.relation(text), find_date(text))
    return card, 'fallback'


def self_check():
    """Small checks of the date rules (run with --check)."""
    # generic examples of common date formats (not taken from the stress set)
    cases = {
        'What happened on 4 July 2010?': '2010-07-04',
        'On the 2nd of May 2011, who': '2011-05-02',
        'after the twenty-first of January, 2009?': '2009-01-21',
        'before September 3rd, 2012': '2012-09-03',
        'reported on October 30, 2007': '2007-10-30',
        'Who did it on 2014-01-01?': '2014-01-01',
    }
    for text, want in cases.items():
        got = find_date(text)
        assert got == want, f'{text!r}: got {got}, want {want}'
    assert find_type('Who came next after 2010-01-01?') == 'next_after'
    assert find_type('Prior to 2010-01-01, who') == 'previous_before'
    assert find_type('Who was it on 2010-01-01?') == 'fact_at_date'
    print('Fallback rule checks passed.')


# =============================================================================
# 4. Command line
# =============================================================================

def main():
    ap = argparse.ArgumentParser(description='Baseline B3: template-matching parser.')
    ap.add_argument('--train', default=str(PROCESSED / 'train.jsonl'),
                    help='training file to learn templates from (default: train.jsonl)')
    ap.add_argument('--gold', nargs='+', default=[str(PROCESSED / 'val.jsonl')],
                    help='one or more gold .jsonl files to predict (default: val.jsonl)')
    ap.add_argument('--tag', default='',
                    help='optional name added to the output files, e.g. minus_regarding')
    ap.add_argument('--show-errors', type=int, default=0, metavar='N',
                    help='print the first N wrong predictions for each gold file')
    ap.add_argument('--check', action='store_true', help='only run the fallback rule checks')
    args = ap.parse_args()

    if args.check:
        self_check()
        return

    train_rows = evaluate.load_jsonl(args.train)
    entities = load_entities()
    templates = learn_templates(train_rows, entities)
    fallback = Fallback(train_rows, templates)
    print(f'Learned {len(templates)} templates from {len(train_rows)} training pairs '
          f'({Path(args.train).name}).')

    PRED_DIR.mkdir(parents=True, exist_ok=True)
    METRIC_DIR.mkdir(parents=True, exist_ok=True)
    suffix = f'_{args.tag}' if args.tag else ''

    for gold_path in map(Path, args.gold):
        gold_rows = evaluate.load_jsonl(gold_path)
        name = gold_path.stem + suffix
        pred_path = PRED_DIR / f'b3_{name}.jsonl'
        metric_path = METRIC_DIR / f'b3_{name}.json'

        # 1. predict every pair and write the predictions file
        sources = Counter()
        with open(pred_path, 'w', encoding='utf-8') as f:
            for row in gold_rows:
                card, source = predict(row['input'], templates, fallback)
                sources[source] += 1
                f.write(json.dumps({'pair_id': row['pair_id'], 'prediction': card, 'source': source},
                                   ensure_ascii=False) + '\n')
        match_rate = sources['template'] / len(gold_rows) if gold_rows else 0.0

        # 2. score it with evaluate.py
        preds = evaluate.load_predictions(pred_path)
        metrics, wrong = evaluate.evaluate(gold_rows, preds)
        print('=' * 78)
        evaluate.print_report(metrics, gold_path, pred_path.relative_to(ROOT))
        print(f'\nTemplate match rate: {100 * match_rate:.2f}% '
              f'({sources["template"]} template, {sources["fallback"]} fallback)')
        for ex in wrong[:args.show_errors]:
            print(f'[{ex["pair_id"]}] {ex["input"]}\n   gold: {ex["gold"]}\n   pred: {ex["prediction"]}')

        # 3. save the numbers for the results table
        with open(metric_path, 'w', encoding='utf-8') as f:
            json.dump({'method': 'B3 templates', 'train': str(args.train), 'gold': str(gold_path),
                       'pred': str(pred_path), 'n_templates': len(templates),
                       'template_match_rate': match_rate, **metrics}, f, indent=2, ensure_ascii=False)
        print(f'Saved predictions to {pred_path.relative_to(ROOT)}')
        print(f'Saved numbers to     {metric_path.relative_to(ROOT)}\n')


if __name__ == '__main__':
    main()
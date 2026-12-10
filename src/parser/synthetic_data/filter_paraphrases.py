"""Filter the Gemini paraphrases so that only safe ones are used for training.

WHERE THIS FILE GOES
    src/parser/synthetic_data/filter_paraphrases.py

WHY THIS SCRIPT EXISTS
    create_synthetic_data.py asked Gemini to reword every TRACE question. Each
    reworded question ("paraphrase") keeps the ORIGINAL note card (target). That
    is only correct if Gemini kept the meaning. If Gemini changed the subject's
    name or the date, the row now teaches the parser to write a subject or a
    date that is NOT in the question, which is the worst error a parser that
    copies subjects and dates can learn.

    Check every paraphrase with code: same exact subject,
    same exact date, same kind of question. Drop any that fail. This script
    does that check, plus the held-out "Regarding the..." style that
    must not leak back into training.

WHAT IT CHECKS (one row at a time; a row that fails ANY check is dropped)
    1. matches_original : the pair_id exists in the original split, and every
                          field except "input" is identical (same target, same
                          metric, same chain...). Catches mix-ups in batching.
    2. target_readable  : the note card can be read by parse_target().
    3. unchanged        : the paraphrase is not just a copy of the original
                          (a copy adds nothing new to training).
    4. subject_exact    : the subject appears in the question EXACTLY as in the
                          note card (same spelling, same capitals, same brackets).
                          "Majid Trust Ravanchi" for "Majid Takht Ravanchi" fails.
    5. date_*           : every date written in the question (ISO like 2010-11-21,
                          or in words like "the ninth of February, 2015") is the
                          note card's date, there is at least one, and it has a year.
                          "November 25, 2010" for 2014-11-25 fails.
    6. direction        : the question still points the right way in time:
                            next_after      -> needs an "after" word (after, following, next...)
                            previous_before -> needs a "before" word (before, prior, preceding...)
                            fact_at_date    -> must not ADD either kind of word
                          A direction word that is already in the original question
                          (e.g. "capitulated before" in a relation name) is ignored.
    7. heldout_style    : starts with "Regarding the" or contains "the target was"
                          (rule 6.3.5). Dropped by default; see --keep-heldout-style.

WHAT IT WRITES (into --out-dir, default data/processed/paraphrase_clean/)
    It NEVER changes any existing file. Every output is a new file.
      <split>_para_clean.jsonl    the paraphrases that passed every check
      <split>_para_dropped.jsonl  the ones that failed, with "drop_reasons"
      <split>_plus_para.jsonl     ORIGINAL questions + clean paraphrases, shuffled
                                  (train/val only; this is the file to TRAIN on)
      filter_summary.json         the counts printed at the end

    IMPORTANT: in <split>_plus_para.jsonl a pair_id appears twice (once for the
    original, once for its paraphrase). That is fine for training, but never
    use it as --gold for evaluate.py, which expects one row per pair_id.

HOW TO RUN (from the project root)
    # normal training data (train only, the default):
    python src/parser/synthetic_data/filter_paraphrases.py

    # train and validation:
    python src/parser/synthetic_data/filter_paraphrases.py --splits train val

    # for the held-out wording T5 variant (rule 6.3.5): keep only paraphrases
    # of questions that are still in train_minus_regarding.jsonl
    python src/parser/synthetic_data/filter_paraphrases.py \
        --restrict-to data/processed/heldout_wording/train_minus_regarding.jsonl \
        --tag minus_regarding

    # the test split may be cleaned for an OPTIONAL extra robustness test,
    # but no <split>_plus_para file is made for it (test is never trained on):
    python src/parser/synthetic_data/filter_paraphrases.py --splits test
"""

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

# --------------------------------------------------------------------------
# 0. Paths
# --------------------------------------------------------------------------
# This file lives in src/parser/synthetic_data/, so the project root is three
# folders up: synthetic_data -> parser -> src -> (root).
_HERE = Path(__file__).resolve()
DEFAULT_ROOT = _HERE.parents[3] if len(_HERE.parents) > 3 else _HERE.parent

SEED = 42  # same seed as the rest of the project, so shuffles are repeatable


# --------------------------------------------------------------------------
# 1. Reading and writing JSONL (one JSON object per line)
# --------------------------------------------------------------------------
def load_jsonl(path):
    """Read a .jsonl file into a list of dicts, skipping blank lines."""
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    """Write a list of dicts as .jsonl. ensure_ascii=False keeps names like
    Oluṣẹgun Ọbasanjọ readable instead of turning them into \\u codes."""
    with open(path, 'w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')


def find_original(processed_dir, split):
    """The original split is called <split>.jsonl in the frozen plan, but
    Markos's merge script renamed it to <split>_original.jsonl. Accept either,
    so this script works whichever name the repo ends up using."""
    for name in (f'{split}.jsonl', f'{split}_original.jsonl'):
        path = processed_dir / name
        if path.exists():
            return path
    sys.exit(f'Could not find {split}.jsonl or {split}_original.jsonl in {processed_dir}')


# --------------------------------------------------------------------------
# 2. Reading dates that are written in words
# --------------------------------------------------------------------------
# Gemini was told to write some dates "verbally", so a question may say
# "February ninth, two thousand fifteen" instead of "2015-02-09". To check the
# date we must turn those words back into numbers.

MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july',
          'august', 'september', 'october', 'november', 'december']
MONTH_NUM = {name: i + 1 for i, name in enumerate(MONTHS)}

# Number words 1..19 as plain numbers ("nine") and as ordinals ("ninth").
_UNITS = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
          'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen',
          'seventeen', 'eighteen', 'nineteen']
_UNITS_ORD = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh',
              'eighth', 'ninth', 'tenth', 'eleventh', 'twelfth', 'thirteenth',
              'fourteenth', 'fifteenth', 'sixteenth', 'seventeenth', 'eighteenth',
              'nineteenth']

# Build a dictionary word -> number for every day of the month, 1..31.
DAY_WORDS = {}
for i, (card, ordi) in enumerate(zip(_UNITS, _UNITS_ORD), start=1):
    DAY_WORDS[card] = i
    DAY_WORDS[ordi] = i
DAY_WORDS.update({'twenty': 20, 'twentieth': 20, 'thirty': 30, 'thirtieth': 30})
for i in range(1, 10):                       # twenty one .. twenty nine
    DAY_WORDS['twenty ' + _UNITS[i - 1]] = 20 + i
    DAY_WORDS['twenty ' + _UNITS_ORD[i - 1]] = 20 + i
DAY_WORDS['thirty one'] = 31
DAY_WORDS['thirty first'] = 31

# Years in words. TRACE's events are 2005-2015, but we accept 2000-2019 so a
# WRONG year in words is read correctly (and then caught as wrong).
YEAR_WORDS = {'two thousand': 2000}
for i in range(1, 20):
    YEAR_WORDS[f'two thousand {_UNITS[i - 1]}'] = 2000 + i      # two thousand fifteen
    YEAR_WORDS[f'two thousand and {_UNITS[i - 1]}'] = 2000 + i  # two thousand and fifteen
for i in range(10, 20):
    YEAR_WORDS[f'twenty {_UNITS[i - 1]}'] = 2000 + i            # twenty fifteen


def _alternation(words):
    """Turn a list of words into a regex 'a|b|c'. Longest first, so that
    'twenty first' is tried before 'twenty' (otherwise 'first' would be left over)."""
    return '|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True))


MONTH_RE = _alternation(MONTHS)
DAY_RE = r'(?:\d{1,2}(?:st|nd|rd|th)?|' + _alternation(DAY_WORDS) + r')'
YEAR_RE = r'(?:\d{4}|' + _alternation(YEAR_WORDS) + r')'
# Optional glue between the day/month and the year: ", 2015", " in 2015",
# ", in the year 2015", " of the year 2015".
YEAR_GLUE = r'(?:\s*,?\s*(?:in\s+|of\s+)?(?:the\s+year\s+(?:of\s+)?)?)'

# Pattern A: month first.  "February 9, 2015" / "February ninth, two thousand fifteen"
PAT_MONTH_FIRST = re.compile(
    rf'\b(?P<mon>{MONTH_RE})\s+(?:the\s+)?(?P<day>{DAY_RE})\b'
    rf'(?:{YEAR_GLUE}(?P<year>{YEAR_RE})\b)?')
# Pattern B: day first.  "the 21st of February, 2014" / "9 February 2015"
PAT_DAY_FIRST = re.compile(
    rf'\b(?P<day>{DAY_RE})\s+(?:day\s+)?(?:of\s+)?(?P<mon>{MONTH_RE})\b'
    rf'(?:{YEAR_GLUE}(?P<year>{YEAR_RE})\b)?')
# ISO dates as TRACE writes them: 2015-02-09
PAT_ISO = re.compile(r'\b(\d{4})-(\d{2})-(\d{2})\b')
# Any stray four-digit year (e.g. "in 2010") outside the dates found above.
PAT_YEAR = re.compile(r'\b(19\d{2}|20\d{2})\b')


def _to_day(text):
    """'21st' -> 21, 'twenty first' -> 21."""
    digits = re.match(r'\d+', text)
    return int(digits.group()) if digits else DAY_WORDS[text]


def _to_year(text):
    """'2015' -> 2015, 'two thousand and fifteen' -> 2015."""
    return int(text) if text.isdigit() else YEAR_WORDS[text]


def find_dates(question):
    """Return every date written in the question as (year, month, day).
    year is None when a month and day appear without any year.

    Example:
        find_dates('On the twenty-first of February in the year 2014, Iran ...')
        -> [(2014, 2, 21)]
    """
    found = []
    # ISO dates first, then blank them out so their digits are not read twice.
    for m in PAT_ISO.finditer(question):
        found.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    text = PAT_ISO.sub(' ', question)

    # Lower-case, and turn hyphens between letters into spaces, so that
    # "Twenty-First" and "twenty first" look the same.
    text = re.sub(r'(?<=[a-z])-(?=[a-z])', ' ', text.lower())
    text = re.sub(r'\s+', ' ', text)

    used_spans = []  # character ranges already read, so A and B do not double-count
    for pattern in (PAT_MONTH_FIRST, PAT_DAY_FIRST):
        for m in pattern.finditer(text):
            if any(m.start() < end and start < m.end() for start, end in used_spans):
                continue  # this stretch of text was already read as a date
            day = _to_day(m.group('day'))
            if not 1 <= day <= 31:
                continue  # e.g. "May 45" is not a date
            year = _to_year(m.group('year')) if m.group('year') else None
            found.append((year, MONTH_NUM[m.group('mon')], day))
            used_spans.append((m.start(), m.end()))

    # Stray years, such as "in 2010" with no month and day, outside the dates above.
    stray_text = text
    for start, end in used_spans:
        stray_text = stray_text[:start] + ' ' * (end - start) + stray_text[end:]
    stray_years = [int(y) for y in PAT_YEAR.findall(stray_text)]
    return found, stray_years


def check_date(question, iso_date):
    """Return a list of problems with the dates in `question` (empty = fine)."""
    target = tuple(int(x) for x in iso_date.split('-'))  # (2015, 2, 9)
    dates, stray_years = find_dates(question)
    problems = []
    if not dates:
        problems.append('date_not_found')
    for year, month, day in dates:
        if year is None:
            problems.append('date_without_year')
        elif (year, month, day) != target:
            problems.append('date_wrong')
    if any(y != target[0] for y in stray_years):
        problems.append('date_wrong_year_elsewhere')
    return sorted(set(problems))


# --------------------------------------------------------------------------
# 3. Direction words (is the question still "next", "previous" or "at"?)
# --------------------------------------------------------------------------
AFTER_WORDS = re.compile(
    r'\b(after|afterwards?|following|followed|next|subsequent(ly)?|later|thereafter|'
    r'in the wake of|in the aftermath of|succeeding|ensuing)\b')
BEFORE_WORDS = re.compile(
    r'\b(before|prior|previous(ly)?|preceding|preceded|earlier|antecedent|'
    r'ahead of|leading up to)\b')


def direction_words(text, pattern):
    """The set of direction words of one kind found in a text."""
    return {m.group(0) for m in pattern.finditer(text.lower())}


def check_direction(paraphrase, original, query_type):
    """Return a list of problems with the time direction (empty = fine).

    Words that are already in the ORIGINAL question are ignored, because they
    belong to TRACE's own wording (for example the relation 'capitulated
    before'), not to the time direction Gemini may have changed."""
    after_new = direction_words(paraphrase, AFTER_WORDS) - direction_words(original, AFTER_WORDS)
    before_new = direction_words(paraphrase, BEFORE_WORDS) - direction_words(original, BEFORE_WORDS)
    has_after = bool(direction_words(paraphrase, AFTER_WORDS))
    has_before = bool(direction_words(paraphrase, BEFORE_WORDS))

    problems = []
    if query_type == 'next_after':
        if not has_after:
            problems.append('direction_missing_after_word')
        if before_new:
            problems.append('direction_has_before_word')
    elif query_type == 'previous_before':
        if not has_before:
            problems.append('direction_missing_before_word')
        if after_new:
            problems.append('direction_has_after_word')
    elif query_type == 'fact_at_date':
        if after_new or before_new:
            problems.append('direction_added_to_fact_question')
    return problems


# Signs that Gemini added its own comments to the question (check 8).
LLM_ARTIFACT = re.compile(r'\*|\(note|note:|\bwait\b|verbal:|original (subject|prompt|date)', re.I)
MAX_CHARS = 300  # the longest original TRACE question is well under this


# --------------------------------------------------------------------------
# 4. All checks for one row
# --------------------------------------------------------------------------
def check_row(para, orig, parse_target, keep_heldout_style):
    """Run every check on one paraphrase row. Return the list of reasons it
    fails (an empty list means the row is kept)."""
    reasons = []

    # 1. Every field except 'input' must match the original row exactly.
    if orig is None:
        return ['no_original_row']
    differing = [k for k in (para.keys() | orig.keys()) if k != 'input' and para.get(k) != orig.get(k)]
    if differing:
        reasons.append('fields_differ_from_original:' + ','.join(sorted(differing)))

    # 2. The note card must be readable.
    card = parse_target(para['target'])
    if card is None:
        return reasons + ['target_unreadable']

    question = para['input'].strip()

    # 3. A copy of the original adds nothing.
    if question == orig['input'].strip():
        reasons.append('unchanged')

    # 4. Subject copied exactly (case-sensitive, brackets included).
    if card['subject'] not in question:
        reasons.append('subject_not_exact')

    # 5. Dates.
    reasons += check_date(question, card['date'])

    # 6. Time direction.
    reasons += check_direction(question, orig['input'], card['type'])

    # 8. Gemini sometimes "thinks out loud" inside its answer, e.g.
    #    "... *(Wait, let's keep the target blank ...)* On February 7, 2015 ..."
    #    Such text is not a question. Very long rows are almost always this.
    #    (Placeholders like "[Target]" are harmless and are kept.)
    if LLM_ARTIFACT.search(question) or len(question) > MAX_CHARS:
        reasons.append('llm_artifact')

    # 7. The held-out wording style must not appear in training data (rule 6.3.5).
    lowered = question.lower()
    if not keep_heldout_style and (lowered.startswith('regarding the') or 'the target was' in lowered):
        reasons.append('heldout_style')

    return reasons


# --------------------------------------------------------------------------
# 5. Small self-test of the date reader (runs every time; takes no time)
# --------------------------------------------------------------------------
def self_test_dates():
    """A few hand-made examples taken from the real paraphrases. If any of
    these fails, the date reader is broken and the script stops."""
    cases = [
        ('On 2010-11-21, UN Security Council imposed', '2010-11-21', []),
        ('Benjamin Netanyahu ... on February ninth, two thousand fifteen.', '2015-02-09', []),
        ('On the twenty-first of February in the year 2014, Iran', '2014-02-21', []),
        ('South Sudan ... on the sixteenth of April, 2012.', '2012-04-16', []),
        ('Dated December 3, 2011, Student (Iran) organized a protest march', '2011-12-03', []),
        ('On November 25, 2010, Japan voiced sharp criticism', '2014-11-25', ['date_wrong']),
        ('Evo Morales conferred with May 16, 2008.', '2008-09-16', ['date_wrong']),
        ('on December sixteenth, who or what was', '2008-12-16', ['date_without_year']),
        ('In the wake of the 2008-12-08 events', '2012-12-08', ['date_wrong']),
        ('Barack Obama may have met Iran.', '2008-01-01', ['date_not_found']),
    ]
    for question, iso, expected in cases:
        got = check_date(question, iso)
        if got != expected:
            sys.exit(f'Date self-test FAILED on {question!r}: expected {expected}, got {got}')
    print(f'Date self-test passed ({len(cases)} cases).')


# --------------------------------------------------------------------------
# 6. Main program
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--splits', nargs='+', default=['train'], choices=['train', 'val', 'test'],
                    help='which splits to filter (default: train only, per plan rule 6.3.1)')
    ap.add_argument('--root', default=str(DEFAULT_ROOT), help='project root (default: found automatically)')
    ap.add_argument('--out-dir', default=None,
                    help='where to write outputs (default: data/processed/paraphrase_clean/)')
    ap.add_argument('--restrict-to', default=None,
                    help='keep only paraphrases whose pair_id is in this .jsonl file '
                         '(use heldout_wording/train_minus_regarding.jsonl for the held-out variant)')
    ap.add_argument('--tag', default='', help='text added to output file names, e.g. minus_regarding')
    ap.add_argument('--keep-heldout-style', action='store_true',
                    help='do NOT drop "Regarding the..." paraphrases (not recommended)')
    args = ap.parse_args()

    root = Path(args.root)
    processed = root / 'data' / 'processed'
    out_dir = Path(args.out_dir) if args.out_dir else processed / 'paraphrase_clean'
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = f'_{args.tag}' if args.tag else ''

    # Reuse the project's own note-card reader, so "readable" means exactly
    # what it means everywhere else (evaluate.py, the pipeline).
    sys.path.insert(0, str(root / 'src' / 'parser'))
    from target_format import parse_target

    self_test_dates()

    # Optional: only keep pair_ids that appear in another file.
    allowed_ids = None
    if args.restrict_to:
        allowed_ids = {row['pair_id'] for row in load_jsonl(args.restrict_to)}
        print(f'Restricting to {len(allowed_ids):,} pair_ids from {args.restrict_to}')

    summary = {}
    for split in args.splits:
        orig_path = find_original(processed, split)
        para_path = processed / f'{split}_augment.jsonl'
        if not para_path.exists():
            sys.exit(f'Missing {para_path}')

        originals = load_jsonl(orig_path)
        orig_by_id = {row['pair_id']: row for row in originals}
        paraphrases = load_jsonl(para_path)

        kept, dropped = [], []
        reason_counts = Counter()
        skipped_by_restrict = 0
        for para in paraphrases:
            if allowed_ids is not None and para['pair_id'] not in allowed_ids:
                skipped_by_restrict += 1
                continue
            reasons = check_row(para, orig_by_id.get(para['pair_id']), parse_target,
                                args.keep_heldout_style)
            if reasons:
                dropped.append({**para, 'drop_reasons': reasons})
                reason_counts.update(r.split(':')[0] for r in reasons)
            else:
                kept.append({**para, 'source': 'paraphrase'})

        # Safety: never overwrite an input file.
        for name in (f'{split}_para_clean{suffix}.jsonl', f'{split}_para_dropped{suffix}.jsonl',
                     f'{split}_plus_para{suffix}.jsonl'):
            if (out_dir / name).resolve() in {orig_path.resolve(), para_path.resolve()}:
                sys.exit(f'Refusing to overwrite an input file: {out_dir / name}')

        write_jsonl(out_dir / f'{split}_para_clean{suffix}.jsonl', kept)
        write_jsonl(out_dir / f'{split}_para_dropped{suffix}.jsonl', dropped)

        # Training file = ALL original questions + the clean paraphrases, shuffled.
        # (Original questions are added back, not replaced: plan section 6.3.)
        combined_n = None
        if split != 'test':
            base = originals
            if allowed_ids is not None:
                base = [r for r in originals if r['pair_id'] in allowed_ids]
            combined = [{**r, 'source': 'original'} for r in base] + kept
            random.Random(SEED).shuffle(combined)
            write_jsonl(out_dir / f'{split}_plus_para{suffix}.jsonl', combined)
            combined_n = len(combined)

        checked = len(kept) + len(dropped)
        summary[split] = {
            'original_file': orig_path.name,
            'paraphrases_checked': checked,
            'skipped_by_restrict_to': skipped_by_restrict,
            'kept': len(kept),
            'dropped': len(dropped),
            'drop_reasons': dict(reason_counts.most_common()),
            'plus_para_rows': combined_n,
        }

        # Print a readable report.
        print(f'\n=== {split} ({orig_path.name} + {para_path.name}) ===')
        if allowed_ids is not None:
            print(f'  skipped (not in --restrict-to): {skipped_by_restrict:,}')
        print(f'  checked : {checked:,}')
        print(f'  kept    : {len(kept):,} ({len(kept) / max(checked, 1):.1%})')
        print(f'  dropped : {len(dropped):,} ({len(dropped) / max(checked, 1):.1%})')
        print('  why dropped (a row can have several reasons):')
        for reason, n in reason_counts.most_common():
            print(f'    {reason:<36} {n:>6,}')
        if combined_n is not None:
            print(f'  -> {split}_plus_para{suffix}.jsonl: {combined_n:,} rows '
                  f'({combined_n - len(kept):,} original + {len(kept):,} paraphrases)')
        else:
            print('  (test split: no _plus_para file; test is never used for training)')

    with open(out_dir / f'filter_summary{suffix}.json', 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2)
    print(f'\nAll outputs are in {out_dir}')


if __name__ == '__main__':
    main()

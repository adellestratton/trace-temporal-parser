"""the structured-query text format that the parser learns to produce.

contains 2 functions: make_target() and parse_target()

make_target() - builds a string and turns underscores into spaces:
    example target string:
        type: next_after | subject: Laos | relation: Engage in diplomatic cooperation | date: 2008-10-14

parse_target() - does reverse of above. returns the four fields, or nothing if the string is malformed.

Used by build_dataset.py (to make targets), by evaluate.py (to score predictions)
and by the pipeline (to read the parser's output).
"""

import re

FIELDS = ['type', 'subject', 'relation', 'date']
QUERY_TYPES = {'fact_at_date', 'next_after', 'previous_before'}
SEP = ' | '
DATE_FULL = re.compile(r'\d{4}-\d{2}-\d{2}')


def make_target(query_type, subject, relation, date):
    """build the target string. `relation` is the raw TRACE label (with underscores)."""
    relation_text = relation.replace('_', ' ')
    parts = [
        'type: ' + query_type,
        'subject: ' + subject,
        'relation: ' + relation_text,
        'date: ' + date,
    ]
    return SEP.join(parts)


def parse_target(text):
    """turn a target string back into a dict, or return None if it is malformed.

    the returned `relation` is converted back to the raw TRACE label (underscores),
    so it can be used directly as a timeline key.
    """
    parts = text.split(SEP)
    if len(parts) != len(FIELDS):
        return None
    out = {}
    for field, part in zip(FIELDS, parts):
        prefix = field + ': '
        if not part.startswith(prefix):
            return None
        out[field] = part[len(prefix):]
    if out['type'] not in QUERY_TYPES:
        return None
    if not DATE_FULL.fullmatch(out['date']):
        return None
    out['relation'] = out['relation'].replace(' ', '_')
    return out
"""Build the free-form stress set.

WHAT THIS IS
------------
TRACE prompts are templated: one fixed wording per relation for six of the seven
metrics, and three wording styles for generality. A parser can score very high on
TRACE just by memorising those templates (a few regex rules, B3, can do it too).
The stress set is 30 to 50 questions written BY HAND in other wording, each with
its correct note card ("gold target"). It shows whether the parser understands
questions or only memorised the templates.

THE RULES
------------------------------------
* Write the questions by hand, NEVER with an LLM. (The paraphrase experiment in
  6.3 trains on LLM-written questions; an LLM-written stress set would only
  measure whether the parser learned that LLM's style.)
* Swap the work: each person writes half the questions, and the OTHER person
  writes the gold target for them. This catches mistakes.
* Never train on it. It is used once, at the very end, for testing only.
* Vary relations, subjects and sentence shapes; include awkward cases (long
  names, dates written as words).

HOW THE SWAP WORKS IN THIS FILE
-------------------------------
Each question is one dictionary in the QUESTIONS list (further down).
  1. The WRITER adds a new dictionary and fills in only "question", "written_by"
     and "tags". The gold fields ("type", "subject", "relation", "date",
     "gold_by") stay as empty strings "".
  2. The OTHER person reads the question and fills in the gold fields and their
     initials in "gold_by".
The script writes only finished rows (gold filled in) to the output file, and
lists the ones still waiting, so you can run it at any time.

HOW TO RUN (from the project root)
----------------------------------
    python src/parser/build_stress_set.py               # check + build the file
    python src/parser/build_stress_set.py --chains      # list test chains to pick subjects/dates from

The second command prints every test chain with a few of its real dates. Using a
test chain means the parser never saw the subject in training, and using a real
date means the question can also run end-to-end through the timeline in Step 8.
(The script refuses train chains.)

It checks every finished question, stops with a clear message on any mistake,
and writes data/processed/stress_set.jsonl (one JSON object per line).
"""

import argparse
import datetime
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# --- make "from target_format import ..." work no matter where we run from ---
# Path(__file__) is this file; .parent is src/parser, where target_format.py lives.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from target_format import make_target, parse_target  # noqa: E402  (import after path fix)

# Project root is two folders up from src/parser/.
ROOT = HERE.parent.parent
PROCESSED = ROOT / 'data' / 'processed'
OUT_FILE = PROCESSED / 'stress_set.jsonl'

# The three query types (the "type" field). Copy one of these strings exactly.
#   fact_at_date     "what happened ON date D?"
#   next_after       "what happened next, strictly AFTER date D?"
#   previous_before  "what happened last, strictly BEFORE date D?"
QUERY_TYPES = ['fact_at_date', 'next_after', 'previous_before']

# Allowed tags. They describe what makes a question hard, so errors can be broken down later (e.g. "the parser fails on dates written in words").
TAGS = {
    'date_words',  # date written in words, not YYYY-MM-DD ("23 June 2005")
    'date_first',  # the date comes before the subject in the sentence
    'passive',     # passive voice / the object comes first
    'long_name',   # subject is 4+ words long
    'punct_name',  # subject contains (), /, ' or -
    'non_ascii',   # subject has non-ASCII letters (e.g. "Raúl Castro")
    'near_dup',    # another subject in the data looks almost the same
    'multi_rel',   # the same subject has several relations in the data, so the
                   # relation must come from the verb, not from the name
}

# -----------------------------------------------------------------------------
# THE QUESTIONS: written by hand
#
# Copy this block for each new question (WRITER fills the first three keys,
# the OTHER person fills the rest):
#
#   {
#       'question':   'Who did Laos work with right after 19 April 2005?',
#       'written_by': 'AS',                 # writer's initials
#       'tags':       ['date_words'],       # from the TAGS list above, or []
#       # ---- gold target: filled in by the OTHER person ----
#       'type':       'next_after',         # one of QUERY_TYPES
#       'subject':    'Laos',               # exactly as TRACE spells it
#       'relation':   'Engage_in_diplomatic_cooperation',  # raw label, WITH underscores
#       'date':       '2005-04-19',         # always YYYY-MM-DD, even if the
#                                           # question writes it in words
#       'gold_by':    'MK',                 # checker's initials (not the writer)
#   },
#
# -----------------------------------------------------------------------------
QUESTIONS = [
    # AS wrote questions; MK filling in details (25 of these)
    { #1
        'question':   'Who was criticized by Cambodia on 12 June 2015?',
        'written_by': 'AS',
        'tags':       ['date_words', 'passive', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Cambodia',            
       'relation':   'Criticize_or_denounce',  
       'date':       '2015-06-12',  
       'gold_by':    'MK',              
    },
    { #2
        'question':   'On 2005-11-08, who did the Government (France) enact a state of emergency for?',
        'written_by': 'AS',
        'tags':       ['date_first', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Government (France)',            
       'relation':   'Impose_state_of_emergency_or_martial_law',  
       'date':       '2005-11-08',  
       'gold_by':    'MK',    
    },
    { #3
        'question':   'What country did Japan declare a ceasefire with on 5 February 2006?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Japan',            
       'relation':   'Declare_truce,_ceasefire',  
       'date':       '2006-02-05',  
       'gold_by':    'MK',    
    },
    { #4
        'question':   'Nuri al-Maliki made a statement about what country on 2 June 2006?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Nuri al-Maliki',            
       'relation':   'Make_statement',  
       'date':       '2006-06-02',  
       'gold_by':    'MK',    
    },
    { #5 
        'question':   'Who did the Special Court (Sierra Leone) charge on 2012-05-02?',
        'written_by': 'AS',
        'tags':       ['punct_name', 'near_dup'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Special Court (Sierra Leone)',            
       'relation':   'Arrest,_detain,_or_charge_with_legal_action',  
       'date':       '2012-05-02',  
       'gold_by':    'MK',    
    },
    { #6
        'question':   'Where did the Police (South Korea) increase their power at on 2015-12-05?',
        'written_by': 'AS',
        'tags':       ['punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Police (South Korea)',            
       'relation':   'Mobilize_or_increase_police_power',  
       'date':       '2015-12-05',  
       'gold_by':    'MK',    
    },
    { #7 
        'question':   'Who did the Military (South Sudan) accuse on 19 November 2015?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel', 'near_dup'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Military (South Sudan)',            
       'relation':   'Accuse',  
       'date':       '2015-11-19',  
       'gold_by':    'MK',    
    },
    { #8
        'question':   'Where did Mahmoud Abbas visit on 2013-07-20?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Mahmoud Abbas',            
       'relation':   'Make_a_visit',  
       'date':       '2013-07-20',  
       'gold_by':    'MK',    
    },
    { #9
        'question':   'What country did Ma Ying Jeou make a hopeful remark for on 2008-04-29?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Ma Ying Jeou',            
       'relation':   'Make_optimistic_comment',  
       'date':       '2008-04-29',  
       'gold_by':    'MK',    
    },
    { #10
        'question':   'On 2011-06-28, Kaoru Yosano made political demands with which country?',
        'written_by': 'AS',
        'tags':       ['date_first', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Kaoru Yosano',            
       'relation':   'Demand',  
       'date':       '2011-06-28',  
       'gold_by':    'MK',    
    },
    { #11
        'question':   'Which country was accused of abusing human rights by the Human Rights Watch on 2011-09-04?',
        'written_by': 'AS',
        'tags':       ['passive'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Human Rights Watch',            
       'relation':   'Accuse_of_human_rights_abuses',  
       'date':       '2011-09-04',  
       'gold_by':    'MK',    
    },
    { #12
        'question':   'What country did Abhisit Vejjajiva break diplomatic relations with following 2009-04-14?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Abhisit Vejjajiva',            
       'relation':   'Reduce_or_break_diplomatic_relations',  
       'date':       '2009-04-14',  
       'gold_by':    'MK',    
    },
    { #13
        'question':   'Before 10 August 2012, which country did Japan limit diplomatic relations with?',
        'written_by': 'AS',
        'tags':       ['date_words', 'date_first', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Japan',            
       'relation':   'Reduce_or_break_diplomatic_relations',  
       'date':       '2012-08-10',  
       'gold_by':    'MK',    
    },
    { #14
        'question':   'Where did Thailand visit after 2008-07-24?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Thailand',            
       'relation':   'Make_a_visit',  
       'date':       '2008-07-24',  
       'gold_by':    'MK',    
    },
    { #15
        'question':   'What country did Yasuo Fukuda make a hopeful remark about before 2007-12-28?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Yasuo Fukuda',            
       'relation':   'Make_optimistic_comment',  
       'date':       '2007-12-28',  
       'gold_by':    'MK',    
    },
    { #16
        'question':   'Who did Cambodia intend to cooperate with diplomatically after 2012-04-21?',
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Cambodia',            
       'relation':   'Express_intent_to_engage_in_diplomatic_cooperation_(such_as_policy_support)',  
       'date':       '2012-04-21',  
       'gold_by':    'MK',    
    },
    { #17
        'question':   'Before 2013-12-15, what country did Cambodia want to extend support for?',
        'written_by': 'AS',
        'tags':       ['date_first', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Cambodia',            
       'relation':   'Express_intent_to_engage_in_diplomatic_cooperation_(such_as_policy_support)',  
       'date':       '2013-12-15',  
       'gold_by':    'MK',    
    },
    { #18
        'question':   'Before 2011-04-19, who did Cambodia reject to settle a dispute with?',
        'written_by': 'AS',
        'tags':       ['date_first', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Cambodia',            
       'relation':   'Reject_plan,_agreement_to_settle_dispute',  
       'date':       '2011-04-19',  
       'gold_by':    'MK',    
    },
    { #19
        'question':   'Who did Benjamin Netanyahu denounce after 2011-10-12?', #HE IS IN OUR DATASET???
        'written_by': 'AS',
        'tags':       ['multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Benjamin Netanyahu',            
       'relation':   'Criticize_or_denounce',  
       'date':       '2011-10-12',  
       'gold_by':    'MK',    
    },
    { #20
        'question':   'Where did the Association of Southeast Asian Nations visit before 17 August 2009?',
        'written_by': 'AS',
        'tags':       ['date_words', 'long_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Association of Southeast Asian Nations',            
       'relation':   'Make_a_visit',  
       'date':       '2009-08-17',  
       'gold_by':    'MK',    
    },
    { #21
        'question':   'With which country did the Association of Southeast Asian Nations cooperate after 26 October 2005?',
        'written_by': 'AS',
        'tags':       ['date_words', 'long_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Association of Southeast Asian Nations',            
       'relation':   'Engage_in_diplomatic_cooperation',  
       'date':       '2005-10-26',  
       'gold_by':    'MK',    
    },
    { #22
        'question':   'The Association of Southeast Asian Nations accused which country after 2011-02-08?',
        'written_by': 'AS',
        'tags':       ['long_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Association of Southeast Asian Nations',            
       'relation':   'Accuse',  
       'date':       '2011-02-08',  
       'gold_by':    'MK',    
    },
    { #23
        'question':   'Who did Alexis Tsipras make an appeal to following 6 June 2015?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Alexis Tsipras',            
       'relation':   'Make_an_appeal_or_request',  
       'date':       '2015-06-06',  
       'gold_by':    'MK',    
    },
    { #24
        'question':   'Which country did Business (Taiwan) cooperate with after 2011-09-03?',
        'written_by': 'AS',
        'tags':       ['punct_name'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Business (Taiwan)',            
       'relation':   'Cooperate_economically',  
       'date':       '2011-09-03',  
       'gold_by':    'MK',    
    },
    { #25
        'question':   'The Government (Nigeria) used military force against who on 2015-10-14?',
        'written_by': 'AS',
        'tags':       ['punct_name'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Government (Nigeria)',            
       'relation':   'Use_conventional_military_force',  
       'date':       '2015-10-14',  
       'gold_by':    'MK',    
    },
    { #26
        'question':   'Oluṣẹgun Ọbasanjọ made a statement before June 27th, 2007 about whom?',
        'written_by': 'AS',
        'tags':       ['date_words', 'non_ascii'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Oluṣẹgun Ọbasanjọ',            
       'relation':   'Make_statement',  
       'date':       '2007-06-27',  
       'gold_by':    'MK',    
    },
    { #27
        'question':   'An Armed Gang (Thailand) assaulted individuals in what country on October 18th, 2006?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Armed Gang (Thailand)',            
       'relation':   'Use_unconventional_violence',  
       'date':       '2006-10-18',  
       'gold_by':    'MK',    
    },
    { #28
        'question':   'The UN Security Council threatened which country on January 10th, 2006?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'UN Security Council',            
       'relation':   'Threaten',  
       'date':       '2006-01-10',  
       'gold_by':    'MK',    
    },
    { #29
        'question':   'Which country did the Armed Rebel (Yemen) surrender to militarily after 2015-04-20?',
        'written_by': 'AS',
        'tags':       ['punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Armed Rebel (Yemen)',            
       'relation':   'Retreat_or_surrender_militarily',  
       'date':       '2015-04-20',  
       'gold_by':    'MK',    
    },
    { #30
        'question':   'Military (New Zealand) offered military aid to who on 2015-08-19?',
        'written_by': 'AS',
        'tags':       ['punct_name'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Military (New Zealand)',            
       'relation':   'Provide_military_aid',  
       'date':       '2015-08-19',  
       'gold_by':    'MK',    
    },
    { #31
        'question':   'Where did a Citizen (Thailand) occupy land at after August 30th, 2008?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Citizen (Thailand)',            
       'relation':   'Occupy_territory',  
       'date':       '2008-08-30',  
       'gold_by':    'MK',    
    },
    { #32
        'question':   'The Military (South Sudan) mobilized troops to which country on January 4th, 2014?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel', 'near_dup'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Military (South Sudan)',            
       'relation':   'Mobilize_or_increase_armed_forces',  
       'date':       '2014-01-04',  
       'gold_by':    'MK',    
    },
    { #33
        'question':   'Japan sanctioned who after October 27th, 2007?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Japan',            
       'relation':   'Impose_embargo,_boycott,_or_sanctions',  
       'date':       '2007-10-27',  
       'gold_by':    'MK',    
    },
    { #34
        'question':   'South Korea granted asylum to people from which country on November 15th, 2010?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'South Korea',            
       'relation':   'Grant_asylum',  
       'date':       '2010-11-15',  
       'gold_by':    'MK',    
    },
    { #35
        'question':   'Who did Jack Straw want to meet on 2014-01-01?',
        'written_by': 'AS',
        'tags':       [],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Jack Straw',            
       'relation':   'Express_intent_to_meet_or_negotiate',  
       'date':       '2014-01-01',  
       'gold_by':    'MK',    
    },
    { #36
        'question':   'Ma Ying Jeou intended to reduce fighting with which country before November 15th, 2013?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Ma Ying Jeou',            
       'relation':   'Express_intent_to_de-escalate_military_engagement',  
       'date':       '2013-11-15',  
       'gold_by':    'MK',    
    },
    { #37
        'question':   'With whom did Japan intend to cooperate after the sixth of March, 2008?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Japan',            
       'relation':   'Express_intent_to_cooperate',  
       'date':       '2008-03-06',  
       'gold_by':    'MK',    
    },
    { #38
        'question':   'Who was the protest conducted by the Citizen (Mauritania) directed towards before January 23rd, 2015?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'passive'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'previous_before',         
       'subject':    'Citizen (Mauritania)',            
       'relation':   'Demonstrate_or_rally',  
       'date':       '2015-01-23',  
       'gold_by':    'MK',    
    },
    { #39
        'question':   'Who was the expression of police strength conducted by the Government (France) directed towards after September 26th, 2014?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel', 'passive'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Government (France)',            
       'relation':   'Demonstrate_military_or_police_power',  
       'date':       '2014-09-26',  
       'gold_by':    'MK',    
    },
    { #40
        'question':   'Yoshihiko Noda held talks with whom on April 10th, 2012?',
        'written_by': 'AS',
        'tags':       ['date_words', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Yoshihiko Noda',            
       'relation':   'Consult',  
       'date':       '2012-04-10',  
       'gold_by':    'MK',    
    },
    { #41
        'question':   'The Police (Malaysia) seized whose property on July 10th, 2006?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'fact_at_date',         
       'subject':    'Police (Malaysia)',            
       'relation':   'Confiscate_property',  
       'date':       '2006-07-10',  
       'gold_by':    'MK',    
    },
    { #42
        'question':   'An Armed Gang (Thailand) carried out a bombing where after August 18th, 2005?',
        'written_by': 'AS',
        'tags':       ['date_words', 'punct_name', 'multi_rel'],
       # ---- gold target: filled in by the OTHER person ----
       'type':       'next_after',         
       'subject':    'Armed Gang (Thailand)',            
       'relation':   'Conduct_suicide,_car,_or_other_non-military_bombing',  
       'date':       '2005-08-18',  
       'gold_by':    'MK',    
    }
]

GOLD_KEYS = ['type', 'subject', 'relation', 'date', 'gold_by']
MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july',
          'august', 'september', 'october', 'november', 'december']


def fail(i, msg):
    """Stop the script with a message that names the question that is wrong."""
    sys.exit(f'ERROR in question #{i + 1}: {msg}')


def load_jsonl(path):
    """Read a .jsonl file (one JSON object per line) into a list of dicts."""
    with open(path, encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def trace_verb_phrases(all_pairs):
    """For each relation, find the fixed verb phrase TRACE uses in reliability prompts.

    A reliability prompt looks like "On 2010-11-21, UN Security Council imposed an
    embargo, boycott, or sanctions against". Removing "On <date>, <subject> " leaves
    the verb phrase. If a stress question contains that exact phrase, it is reusing
    TRACE wording, which defeats the purpose, so we warn about it.
    """
    phrases = {}
    for r in all_pairs:
        if r['metric'] != 'reliability':
            continue
        subject, relation = r['chain_id'].split(' || ')
        prefix = re.match(r'On \d{4}-\d{2}-\d{2}, ', r['input'])
        rest = r['input'][prefix.end():]
        if rest.startswith(subject + ' '):
            phrases.setdefault(relation, rest[len(subject) + 1:].strip())
    return phrases


def list_test_chains(all_pairs):
    """Print every test chain with up to 5 of its real dates (for --chains).

    The dates come from the reliability prompts of that chain, so they are dates
    on which the chain really has an event.
    """
    dates = defaultdict(set)
    for r in all_pairs:
        if r['split'] == 'test' and r['metric'] == 'reliability':
            dates[r['chain_id']].add(re.search(r'\d{4}-\d{2}-\d{2}', r['input']).group())
    print(f'{len(dates)} test chains (subject || relation): example dates\n')
    for chain in sorted(dates):
        print(f'{chain}\n    {", ".join(sorted(dates[chain])[:5])}')


def check_question(i, q, relations, chain_split, trace_inputs, verb_phrases):
    """Run every check on one FINISHED question. Stops the script on a mistake.

    Returns (target string, chain_id, split) when everything is fine.
    """
    question, subject, relation, date = q['question'], q['subject'], q['relation'], q['date']

    # 1. the swap rule: the gold target must be written by the other person
    if not q['written_by'] or q['gold_by'] == q['written_by']:
        fail(i, 'written_by must be set, and gold_by must be a DIFFERENT person')

    # 2. tags must come from the allowed list (catches typos like "date_word")
    unknown = set(q['tags']) - TAGS
    if unknown:
        fail(i, f'unknown tag(s) {unknown}; allowed: {sorted(TAGS)}')

    # 3. the query type must be one of the three
    if q['type'] not in QUERY_TYPES:
        fail(i, f'type {q["type"]!r} must be one of {QUERY_TYPES}')

    # 4. the relation must be one of the 47 labels the parser can learn
    if relation not in relations:
        fail(i, f'relation {relation!r} is not in relations.json '
                f'(use the raw label with underscores)')

    # 5. the date must be a real calendar date in ISO form
    try:
        d = datetime.date.fromisoformat(date)
    except ValueError:
        fail(i, f'date {date!r} is not a valid YYYY-MM-DD date')

    # 6. the subject must appear exactly as written, so the parser can copy it
    if subject not in question:
        fail(i, f'subject {subject!r} does not appear exactly in the question')

    # 7. the date must appear in the question, either as ISO or in words
    if 'date_words' in q['tags']:
        # check that the month name and year are there (the day can be "3rd",
        # "third", "3" and so on, so we do not check it)
        if MONTHS[d.month - 1] not in question.lower() or str(d.year) not in question:
            fail(i, f'tagged date_words but the month/year of {date} is not in the text')
        if date in question:
            fail(i, 'tagged date_words but the ISO date is in the text')
    elif date not in question:
        fail(i, f'ISO date {date} not found in the question '
                f'(if it is written in words, add the tag "date_words")')

    # 8. the chain must exist, and must not be a train chain
    chain_id = f'{subject} || {relation}'
    split = chain_split.get(chain_id)
    if split is None:
        fail(i, f'chain {chain_id!r} does not exist in the data '
                f'(run with --chains to see the test chains)')
    if split == 'train':
        fail(i, f'chain {chain_id!r} is a TRAIN chain; use a test chain')

    # 9. no copying of a real TRACE prompt
    if question in trace_inputs:
        fail(i, 'question is identical to a TRACE prompt')

    # 10. build the gold target with the SAME function as the training data,
    #     then make sure it reads back to exactly what we put in (round trip)
    target = make_target(q['type'], subject, relation, date)
    expected = {'type': q['type'], 'subject': subject, 'relation': relation, 'date': date}
    if parse_target(target) != expected:
        fail(i, f'round trip failed for {target!r}')

    # 11. soft warning (does not stop): the question reuses TRACE's verb phrase
    phrase = verb_phrases.get(relation)
    if phrase and phrase in question:
        print(f'WARNING #{i + 1}: reuses TRACE wording "{phrase}"; consider rewording')

    return target, chain_id, split


def main():
    parser = argparse.ArgumentParser(description='Check and build the stress set.')
    parser.add_argument('--chains', action='store_true',
                        help='only list the test chains with example dates, then stop')
    args = parser.parse_args()

    # ---- load the reference files we check against ----
    relations = set(json.load(open(PROCESSED / 'relations.json', encoding='utf-8')))
    all_pairs = load_jsonl(PROCESSED / 'all_pairs.jsonl')

    if args.chains:
        list_test_chains(all_pairs)
        return

    # chain_id -> split, e.g. "Laos || Engage_in_diplomatic_cooperation" -> "test"
    chain_split = {r['chain_id']: r['split'] for r in all_pairs}
    trace_inputs = {r['input'] for r in all_pairs}
    verb_phrases = trace_verb_phrases(all_pairs)

    rows, pending, seen = [], [], set()
    for i, q in enumerate(QUESTIONS):
        # fill in any missing keys with "" (or [] for tags) so a half-written
        # entry does not crash the script
        q = {'question': '', 'written_by': '', 'tags': [], **{k: '' for k in GOLD_KEYS}, **q}

        if not q['question'].strip():
            fail(i, 'question text is empty')
        if q['question'] in seen:
            fail(i, 'duplicate question')
        seen.add(q['question'])

        # a question waiting for its gold target: skip it for now, list it below
        if not all(q[k] for k in GOLD_KEYS):
            pending.append((i, q))
            continue

        target, chain_id, split = check_question(
            i, q, relations, chain_split, trace_inputs, verb_phrases)
        rows.append({
            'pair_id': f'stress_{i + 1:02d}',  # string id, cannot clash with TRACE ids
            'input': q['question'],
            'target': target,
            'query_type': q['type'],
            'relation': q['relation'],
            'subject': q['subject'],
            'chain_id': chain_id,
            'chain_split': split,
            'tags': q['tags'],
            'written_by': q['written_by'],
            'gold_by': q['gold_by'],
        })

    # ---- write the file (finished questions only) ----
    with open(OUT_FILE, 'w', encoding='utf-8') as f:
        for row in rows:
            # ensure_ascii=False keeps names like "Raúl Castro" readable
            f.write(json.dumps(row, ensure_ascii=False) + '\n')

    # ---- print a summary (paste the final one into docs/decisions.md) ----
    print(f'Finished questions: {len(rows)}  (written to {OUT_FILE.relative_to(ROOT)})')
    print(f'Waiting for gold  : {len(pending)}')
    for i, q in pending:
        print(f'    #{i + 1} (by {q["written_by"] or "?"}): {q["question"]}')
    if rows:
        print('Written by     :', dict(Counter(r['written_by'] for r in rows)))
        print('Query types    :', dict(Counter(r['query_type'] for r in rows)))
        print('Relations      :', len({r['relation'] for r in rows}), 'distinct of', len(relations))
        print('Subjects       :', len({r['subject'] for r in rows}), 'distinct')
        print('Chain splits   :', dict(Counter(r['chain_split'] for r in rows)))
        print('Tags           :', dict(Counter(t for r in rows for t in r['tags'])))
    total = len(rows) + len(pending)
    if not 30 <= total <= 50:
        print(f'\nNote: the tutorial asks for 30 to 50 questions; you have {total}.')
    if pending:
        print('Not finished: some questions still need their gold target.')


if __name__ == '__main__':
    main()

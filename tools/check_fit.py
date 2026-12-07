# Checks shortened strings against the size of their text box.
# Usage: python -I check_fit.py <work list json> <answers json>
# The work list is the "needs shortening" file; answers are [{"id": "T/R/C", "ru": "text with ' / ' breaks optional"}].
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reflow import BOXES, balanced
from textmodel import ESC

TOKEN = re.compile(r'\{([A-Za-z][0-9]*)\}')


def main(work_path, answers_path):
    work = {'%d/%d/%d' % (w['table'], w['rec'], w['col']): w for w in json.load(open(work_path, encoding='utf-8'))}
    answers = json.load(open(answers_path, encoding='utf-8'))
    got, bad = set(), 0
    for a in answers:
        ident = a.get('id')
        if ident not in work:
            print('UNKNOWN ID', ident); bad += 1; continue
        got.add(ident)
        text = TOKEN.sub(lambda m: '\x1b' + m.group(1), a['ru'].replace(' / ', ' '))
        cap, lines = BOXES[work[ident]['group']][1], BOXES[work[ident]['group']][2]
        if sorted(ESC.findall(text)) != sorted(ESC.findall(work[ident]['ru'])):
            print('CODES DIFFER', ident); bad += 1; continue
        if balanced(text, cap, lines) is None:
            from reflow import wrap
            need = len(wrap([w for w in text.split(' ') if w], cap))
            print('TOO LONG %s: needs %d lines, box has %d (cut about %d%% more)' % (ident, need, lines, round(100 * (need - lines) / need)))
            bad += 1
    missing = sorted(set(work) - got)
    print('answers: %d | fit: %d | problems: %d | missing: %d %s' % (len(answers), len(got) - bad, bad, len(missing), missing[:10]))
    return 0 if not bad and not missing else 1


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.exit(main(sys.argv[1], sys.argv[2]))

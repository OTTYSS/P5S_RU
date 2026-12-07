# Turns the shortened strings written by the agents into a patch: checks tokens and characters,
# then breaks each string into lines for its box.
# Usage: python -I merge_shorten.py <build dir the work list was made from> <patch file to write>
import glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reflow import BOXES, balanced
from textmodel import ESC, load, ru_text

TOKEN = re.compile(r'\{([A-Za-z][0-9]*)\}')

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tables = load(sys.argv[1])
    allowed = set()
    for tr, te, raw in tables.values():
        for s in tr.strings:
            allowed.update(ru_text(s))
    work = {'%d/%d/%d' % (w['table'], w['rec'], w['col']): w for w in json.load(open('work_shorten_list.json', encoding='utf-8'))}
    out, bad, seen = [], [], set()
    for path in sorted(glob.glob('out/shorten_*.json')):
        for a in json.load(open(path, encoding='utf-8')):
            ident = a.get('id')
            if ident not in work or ident in seen:
                bad.append((ident, 'unknown or repeated id')); continue
            seen.add(ident)
            w = work[ident]
            text = ' '.join(TOKEN.sub(lambda m: '\x1b' + m.group(1), a['ru'].replace(' / ', ' ')).split())
            if sorted(ESC.findall(text)) != sorted(ESC.findall(w['ru'])):
                bad.append((ident, 'control codes changed')); continue
            if set(text) - allowed or '{' in text:
                bad.append((ident, 'characters without a glyph: %r' % ''.join(sorted(set(text) - allowed)))); continue
            broken = balanced(text, BOXES[w['group']][1], BOXES[w['group']][2])
            if broken is None:
                bad.append((ident, 'still too long')); continue
            out.append({'table': w['table'], 'rec': w['rec'], 'col': w['col'], 'text': broken})
    missing = sorted(set(work) - seen)
    json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('shortened and fitted: %d of %d | rejected: %d %s | missing: %d %s' % (len(out), len(work), len(bad), bad[:12], len(missing), missing[:12]))

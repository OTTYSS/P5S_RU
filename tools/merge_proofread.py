# Collects the corrections written by the proofreading agents, validates each one against the base
# translation and the English original, and writes the accepted ones as a patch file.
import collections, difflib, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textmodel import ESC, PLACE, load, ru_text

TOKEN = re.compile(r'\{([A-Za-z][0-9]*)\}')
PLACEHOLDER = re.compile(r'%[0-9]*[sd]')
MIN_SIMILARITY = {'speaker': 0.6, 'addressee': 0.6, 'name': 0.6, 'codes': 0.6, 'meaning': 0.0}


def from_agent(text):
    return TOKEN.sub(lambda m: '\x1b' + m.group(1), text.replace(' / ', '\n'))


def main():
    tables = load()
    allowed = set()
    for tr, te, raw in tables.values():
        for s in tr.strings:
            allowed.update(ru_text(s))
    sent = set()
    for path in glob.glob('chunks/chunk_*.txt'):
        sent.update(re.findall(r'^\[(\d+/\d+/\d+)\]', open(path, encoding='utf-8').read(), re.M))
    accepted, rejected, by_why, seen = {}, [], collections.Counter(), set()
    for path in sorted(glob.glob('out/chunk_*.json')):
        try:
            items = json.load(open(path, encoding='utf-8'))
        except ValueError as e:
            print('UNREADABLE', path, e); continue
        for it in items:
            ident, why = str(it.get('id', '')), str(it.get('why', ''))
            def no(reason):
                rejected.append({'file': os.path.basename(path), 'id': ident, 'why': why, 'reason': reason, 'ru': it.get('ru')})
            if ident not in sent or ident in seen:
                no('unknown or repeated id'); continue
            seen.add(ident)
            t, r, c = map(int, ident.split('/'))
            tr, te, raw = tables[t]
            base = ru_text(tr.strings[tr.refs[r][c]]); en = te.strings[te.refs[r][c]].decode('utf-8', 'replace')
            if ' / ' in base or '{' in base:
                no('base line has a literal " / " or brace, needs manual handling'); continue
            text = from_agent(str(it.get('ru', ''))).strip(' ')
            if not text or text == base:
                no('empty or unchanged'); continue
            if '{' in text or '}' in text:
                no('unknown token'); continue
            bad = sorted(set(text) - allowed)
            if bad:
                no('characters without a glyph: %r' % ''.join(bad)); continue
            codes = sorted(ESC.findall(text))
            if codes != sorted(ESC.findall(en)) and codes != sorted(ESC.findall(base)):
                no('control codes match neither the original nor the base line'); continue
            ph = sorted(PLACEHOLDER.findall(text))
            if ph != sorted(PLACEHOLDER.findall(en)) and ph != sorted(PLACEHOLDER.findall(base)):
                no('placeholders differ'); continue
            if len(text) > len(base) * 1.35 + 12:
                no('much longer than the base line'); continue
            sim = difflib.SequenceMatcher(None, base, text).ratio()
            if sim < MIN_SIMILARITY.get(why, 0.6):
                no('rewritten too heavily for a "%s" fix (similarity %.2f)' % (why, sim)); continue
            accepted[ident] = {'table': t, 'rec': r, 'col': c, 'text': text, 'why': why, 'base': base, 'en': en}
            by_why[why] += 1
    json.dump([{k: v[k] for k in ('table', 'rec', 'col', 'text')} for v in accepted.values()],
              open('patches/20_proofread.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(list(accepted.values()), open('work_proofread_accepted.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(rejected, open('work_proofread_rejected.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('output files:', len(glob.glob('out/chunk_*.json')), '| accepted:', len(accepted), dict(by_why), '| rejected:', len(rejected),
          dict(collections.Counter(x['reason'].split(':')[0].split(' (')[0] for x in rejected)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()

# Finds strings of the translation that take more lines than their text box shows and re-breaks them.
# Capacities are in the units of textmodel.width(). They come from the widest line the English localizers
# left unbroken in each box type, and from the player's screenshots (story box: 49.2 fits; hub box: 38.1 fits, 44.6 wraps).
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from textmodel import ESC, PLACE, group_of, load, ru_text, width

#        group: (capacity used to predict the game's own wrapping, capacity for new breaks, lines shown)
BOXES = {
    'dialogue': (49.5, 47.0, 3),
    't40':      (43.5, 41.5, 3),
    't24':      (42.5, 40.5, 3),
    't32':      (34.0, 32.5, 3),
    't48':      (42.5, 40.5, 3),
    't8178':    (50.0, 48.0, 2),
    't64.c2':   (41.0, 39.5, 4),
}


def wrap(words, cap):
    lines, cur = [], ''
    for w in words:
        trial = (cur + ' ' + w) if cur else w
        if cur and width(trial) > cap:
            lines.append(cur); cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def visual_lines(text, cap):
    return sum(max(1, len(wrap(part.split(' '), cap))) for part in text.split('\n'))


def balanced(text, cap, max_lines):
    """Re-breaks the whole string into the fewest lines that fit, then evens the line widths out.
    Returns None when the text cannot fit into max_lines."""
    words = [w for w in text.replace('\n', ' ').split(' ') if w]
    need = len(wrap(words, cap))
    if need > max_lines:
        return None
    lo, hi = max(width(w) for w in words), cap
    for _ in range(24):                      # smallest capacity that still gives the same number of lines
        mid = (lo + hi) / 2
        if len(wrap(words, mid)) <= need:
            hi = mid
        else:
            lo = mid
    return '\n'.join(wrap(words, hi))


def scan(tables):
    """Yields (table, rec, col, group, russian text, english text) for every string that overflows its box."""
    for i, (tr, te, raw) in tables.items():
        for r in range(tr.count):
            for c in range(len(tr.fields)):
                g = group_of(i, tr.rec_size, c)
                if g not in BOXES:
                    continue
                u = ru_text(tr.strings[tr.refs[r][c]])
                if not u or u.startswith(PLACE):
                    continue
                if visual_lines(u, BOXES[g][0]) > BOXES[g][2]:
                    yield i, r, c, g, u, te.strings[te.refs[r][c]].decode('utf-8', 'replace')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tables = load(sys.argv[1] if len(sys.argv) > 1 else None)
    fixed, stuck, per = [], [], collections.Counter()
    for i, r, c, g, u, e in scan(tables):
        new = balanced(u, BOXES[g][1], BOXES[g][2])
        per[(g, 'reflowed' if new else 'needs shortening')] += 1
        if new:
            fixed.append({'table': i, 'rec': r, 'col': c, 'text': new})
        else:
            stuck.append({'table': i, 'rec': r, 'col': c, 'group': g, 'ru': u, 'en': e})
    json.dump(fixed, open('patches/10_reflow.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(stuck, open(sys.argv[2] if len(sys.argv) > 2 else 'work_too_long.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for k, v in sorted(per.items()):
        print(k, v)
    print('reflowed:', len(fixed), '| need shortening:', len(stuck))

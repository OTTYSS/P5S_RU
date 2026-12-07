# Final audit of a built translation archive against the pristine translation and the English original.
# Usage: python -I audit.py <build dir>
import collections, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from linkdata import LinkData, read_index
from reflow import scan
from config import HERE, ORIG_BIN, ORIG_IDX
from textmodel import ESC, PLACE, load, ru_text

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    build = sys.argv[1]
    new, old = load(build), load()
    changed = json.load(open(os.path.join(HERE, 'p5s_changed_ids.json')))
    # 1. structure: same tables, same record counts, record bytes other than string offsets untouched
    assert set(new) == set(old)
    for i in new:
        a, b = new[i][0], old[i][0]
        assert (a.count, a.rec_size) == (b.count, b.rec_size), i
        for ra, rb in zip(a.records, b.records):
            keep = [k for k in range(0, a.rec_size) if k // 4 * 4 not in a.fields]
            assert all(ra[k] == rb[k] for k in keep), i
    print('1. structure: %d tables, record counts and non-text fields identical to the base' % len(new))
    # 2. every entry that is not a translated table is byte-identical to the original game archive
    bi, oi = read_index(os.path.join(build, 'LINKDATA.IDX')), read_index(ORIG_IDX)
    nb, ob = LinkData(os.path.join(build, 'LINKDATA.IDX'), os.path.join(build, 'LINKDATA.BIN')), LinkData(ORIG_IDX, ORIG_BIN)
    same = sum(1 for n in range(len(oi)) if n not in changed and nb.raw(n) == ob.raw(n))
    print('2. untouched entries identical to the original game archive: %d of %d' % (same, len(oi) - len(changed)))
    assert same == len(oi) - len(changed)
    # 3. text statistics
    diff = codes_new = codes_old = empty = par = 0
    for i in new:
        tn, te, _ = new[i]; to = old[i][0]
        for r in range(tn.count):
            for c in range(len(tn.fields)):
                u, o = ru_text(tn.strings[tn.refs[r][c]]), ru_text(to.strings[to.refs[r][c]])
                e = te.strings[te.refs[r][c]].decode('utf-8', 'replace')
                diff += u != o
                if o and not u: empty += 1
                if not o or o.startswith(PLACE): continue
                codes_new += sorted(ESC.findall(u)) != sorted(ESC.findall(e))
                codes_old += sorted(ESC.findall(o)) != sorted(ESC.findall(e))
                par += bool(re.search(r'[а-яё]\((?:а|ла|ась)\)', u))
    print('3. strings changed: %d | emptied by mistake: %d | control-code mismatches: %d before, %d now | "(а)" placeholders left: %d' % (diff, empty, codes_old, codes_new, par))
    assert empty == 0
    before = collections.Counter(g for i, r, c, g, u, e in scan(old)); after = collections.Counter(g for i, r, c, g, u, e in scan(new))
    print('4. strings overflowing their box: %d before %s | %d now %s' % (sum(before.values()), dict(before), sum(after.values()), dict(after)))

# Applies text patches to the Russian translation of Persona 5 Strikers and builds a new LINKDATA pair.
# The base is always the pristine translator archive kept in base_ru/, so builds are repeatable.
#
# Patch files: JSON lists of {"table": int, "rec": int, "col": int, "text": str}.
# "text" is written in plain Cyrillic; line breaks are "\n", control codes are ESC (\u001b) + letter + digits.
#
# Usage: python -I p5s_patch.py build <out_dir> <patch.json> [<patch.json> ...]
#        python -I p5s_patch.py install <out_dir>          (copies the built pair into the game, keeps a backup)
import datetime, filecmp, hashlib, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import BACKUP_DIR, BASE_DIR, BASE_SHA256, HERE, ORIG_BIN, ORIG_IDX, TARGET_DIR
from linkdata import LinkData, read_index, unscramble
from repack import rebuild
from strtable import StringTable
from charmap import TABLE

BASE_BIN = os.path.join(BASE_DIR, 'LINKDATA.BIN')
BASE_IDX = os.path.join(BASE_DIR, 'LINKDATA.IDX')

TO_GAME = {ord(v): chr(k) for k, v in TABLE.items()}     # Cyrillic letter -> code point used by the game font
ESC = re.compile('\x1b[A-Za-z][0-9]*')
PLACEHOLDER = re.compile(r'%[0-9]*[sd]')


def decode(raw):
    return raw.decode('utf-8').translate(TABLE)


def encode(text):
    return text.translate(TO_GAME).encode('utf-8')


def check_base():
    """The patches are positional: refuse to build from any other translation build."""
    for name, want in BASE_SHA256.items():
        h = hashlib.sha256()
        with open(os.path.join(BASE_DIR, name), 'rb') as f:
            for block in iter(lambda: f.read(1 << 20), b''):
                h.update(block)
        if h.hexdigest() != want:
            sys.exit('%s in %s is not the translation release 0.2 the patches were made for' % (name, BASE_DIR))


def load_patches(paths):
    merged = {}
    for path in paths:
        for p in json.load(open(path, encoding='utf-8')):
            merged[(p['table'], p['rec'], p['col'])] = p['text']
    return merged


def build(out_dir, patch_paths):
    check_base()
    fields = json.load(open(os.path.join(HERE, 'p5s_fields.json')))
    base = LinkData(BASE_IDX, BASE_BIN)
    orig = LinkData(ORIG_IDX, ORIG_BIN)
    patches = load_patches(patch_paths)
    by_table = {}
    for (table, rec, col), text in patches.items():
        by_table.setdefault(table, []).append((rec, col, text))
    # Characters the translator's text already uses: anything else may have no glyph in the patched font.
    allowed = set()
    tables = {}
    for key, f in fields.items():
        i = int(key)
        tables[i] = StringTable(unscramble(base.raw(i), i), f)
        for s in tables[i].strings:
            allowed.update(s.decode('utf-8', 'replace'))
    problems, changed = [], 0
    replacements = {}
    for i, t in tables.items():
        en = StringTable(unscramble(orig.raw(i), i), fields[str(i)]) if i in by_table else None
        for rec, col, text in by_table.get(i, []):
            if rec >= t.count or col >= len(t.fields):
                problems.append('table %d rec %d col %d: no such field' % (i, rec, col)); continue
            enc = encode(text)
            bad = sorted(set(enc.decode('utf-8')) - allowed)
            if bad:
                problems.append('table %d rec %d col %d: characters without a glyph %r' % (i, rec, col, bad)); continue
            src = en.strings[en.refs[rec][col]].decode('utf-8', 'replace')
            was = decode(t.strings[t.refs[rec][col]])
            codes = sorted(ESC.findall(text))
            if codes != sorted(ESC.findall(src)) and codes != sorted(ESC.findall(was)):
                problems.append('table %d rec %d col %d: control codes match neither the original nor the base line %r vs %r' % (
                    i, rec, col, ESC.findall(src), ESC.findall(text))); continue
            holders = sorted(PLACEHOLDER.findall(text))
            if holders != sorted(PLACEHOLDER.findall(src)) and holders != sorted(PLACEHOLDER.findall(was)):
                problems.append('table %d rec %d col %d: placeholders match neither the original nor the base line' % (i, rec, col)); continue
            idx = t.refs[rec][col]
            if sum(row.count(idx) for row in t.refs) != 1:
                # The pool string is shared by several fields: give this field its own copy.
                t.strings.append(enc)
                t.refs[rec][col] = len(t.strings) - 1
            else:
                t.strings[idx] = enc
            changed += 1
        replacements[i] = unscramble(t.build(), i)       # the scrambling is symmetric
    if problems:
        print('NOT BUILT, %d problem(s):' % len(problems))
        for p in problems[:40]:
            print('  ', p)
        return False
    os.makedirs(out_dir, exist_ok=True)
    out_bin, out_idx = os.path.join(out_dir, 'LINKDATA.BIN'), os.path.join(out_dir, 'LINKDATA.IDX')
    rebuild(read_index(ORIG_IDX), ORIG_BIN, replacements, out_bin, out_idx)
    # Read the result back: every table must parse and every patched field must hold the new text.
    check = LinkData(out_idx, out_bin)
    for i in tables:
        t = StringTable(unscramble(check.raw(i), i), fields[str(i)])
        for rec, col, text in by_table.get(i, []):
            if decode(t.strings[t.refs[rec][col]]) != text:
                print('VERIFY FAILED at table %d rec %d col %d' % (i, rec, col)); return False
    print('built %s | patched fields: %d | tables touched: %d | archive size %d' % (out_dir, changed, len(by_table), os.path.getsize(out_bin)))
    return True


def install(out_dir):
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    keep = os.path.join(BACKUP_DIR, 'P5S_update_before_patch_' + stamp)
    os.makedirs(keep)
    for name in ('LINKDATA.BIN', 'LINKDATA.IDX'):
        shutil.copy2(os.path.join(TARGET_DIR, name), os.path.join(keep, name))
        if not filecmp.cmp(os.path.join(TARGET_DIR, name), os.path.join(keep, name), shallow=False):
            sys.exit('backup of %s does not match, nothing installed' % name)
    for name in ('LINKDATA.BIN', 'LINKDATA.IDX'):
        shutil.copy2(os.path.join(out_dir, name), os.path.join(TARGET_DIR, name))
        if not filecmp.cmp(os.path.join(out_dir, name), os.path.join(TARGET_DIR, name), shallow=False):
            sys.exit('installed %s does not match the build' % name)
    print('installed into %s | previous files kept in %s' % (TARGET_DIR, keep))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'build':
        sys.exit(0 if build(sys.argv[2], sys.argv[3:]) else 1)
    if sys.argv[1] == 'install':
        install(sys.argv[2])

# Shared helpers for analysing the translation: loading both archives and estimating rendered line widths.
import json, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import BASE_DIR, HERE, ORIG_BIN, ORIG_IDX
from linkdata import LinkData, unscramble
from strtable import StringTable, HEADER
from charmap import TABLE

ESC = re.compile('\x1b[A-Za-z][0-9]*')
PLACE = '未作成'
NARROW = set(" .,!?:;'\"|iljtfrI()[]-")
WIDE = set('шщжюыфмШЩЖЮЫФМДWMmw@%—')


def load(base_dir=None):
    """Returns {table id: (russian StringTable, english StringTable, raw russian bytes)}."""
    base_dir = base_dir or BASE_DIR
    fields = json.load(open(os.path.join(HERE, 'p5s_fields.json')))
    ru = LinkData(os.path.join(base_dir, 'LINKDATA.IDX'), os.path.join(base_dir, 'LINKDATA.BIN'))
    en = LinkData(ORIG_IDX, ORIG_BIN)
    out = {}
    for key, f in fields.items():
        i = int(key)
        raw = unscramble(ru.raw(i), i)
        out[i] = (StringTable(raw, f), StringTable(unscramble(en.raw(i), i), f), raw)
    return out


def ru_text(raw):
    return raw.decode('utf-8', 'replace').translate(TABLE)


def width(line):
    """Approximate rendered width of one line in units of an average letter. Control codes take no space,
    a substituted name (code S) is counted as 6 letters, a button icon (code P) as 2."""
    w = 0.0
    for m in ESC.finditer(line):
        w += 6 if m.group()[1] == 'S' else (2 if m.group()[1] == 'P' else 0)
    for ch in ESC.sub('', line):
        w += 0.55 if ch in NARROW else (1.25 if ch in WIDE else 1.0)
    return w


def group_of(table_id, rec_size, col):
    """Strings that share a text box: all story dialogue files form one group, other tables go by table and column."""
    return 'dialogue' if rec_size == 16 else 't%d' % table_id if rec_size <= 12 else 't%d.c%d' % (table_id, col)

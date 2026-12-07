# Copies the index of the original LINKDATA archive out of game.exe into orig_LINKDATA.IDX.
# The game keeps this index inside the executable; the tools need it to read the original (English) archive.
# Usage: python -I extract_index.py
import os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import EXE_INDEX_OFFSET, EXE_MARKER, EXE_MARKER_OFFSET, GAME_EXE, INDEX_ENTRIES, ORIG_BIN, ORIG_IDX

if __name__ == '__main__':
    with open(GAME_EXE, 'rb') as f:
        f.seek(EXE_MARKER_OFFSET)
        if f.read(len(EXE_MARKER)) != EXE_MARKER:
            sys.exit('game.exe is not the Steam build this translation supports')
        f.seek(EXE_INDEX_OFFSET)
        raw = f.read(INDEX_ENTRIES * 32)
    end = max(off + packed for off, unpacked, packed, flag in struct.iter_unpack('<4Q', raw))
    if end != os.path.getsize(ORIG_BIN):
        sys.exit('the index does not match data/pd_ww/LINKDATA.BIN (%d vs %d bytes)' % (end, os.path.getsize(ORIG_BIN)))
    with open(ORIG_IDX, 'wb') as f:
        f.write(raw)
    print('written %s: %d entries' % (ORIG_IDX, INDEX_ENTRIES))

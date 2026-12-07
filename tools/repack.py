# Rebuilds a LINKDATA pair (BIN + IDX) with some entries replaced.
# Every byte outside the replaced entries is copied from the source archive, including the padding between
# entries; offsets of the entries that follow a resized one are shifted by the size difference.
import struct


def rebuild(index, src_bin_path, replacements, out_bin_path, out_idx_path):
    """index: list of (offset, unpacked size, packed size, flag) in index order;
    replacements: {entry number: stored bytes, already scrambled, for uncompressed entries only}."""
    order = sorted((off, n) for n, (off, usize, psize, flag) in enumerate(index) if psize)
    for (off1, n1), (off2, n2) in zip(order, order[1:]):
        if off1 + index[n1][2] > off2:
            raise ValueError('entries %d and %d overlap' % (n1, n2))
    new_index = list(index)
    shifts = []                      # (source offset where the shift starts to apply, cumulative shift)
    with open(src_bin_path, 'rb') as src, open(out_bin_path, 'wb') as out:
        pos = 0                      # read position in the source archive
        delta = 0
        for off, n in order:
            usize, psize, flag = index[n][1:]
            src.seek(pos)
            out.write(src.read(off - pos))          # padding or untouched bytes before this entry
            if n in replacements:
                if flag:
                    raise ValueError('entry %d is compressed, replacement is not supported' % n)
                data = replacements[n]
                new_index[n] = (off + delta, len(data), len(data), flag)
                out.write(data)
                delta += len(data) - psize
                shifts.append((off + psize, delta))
            else:
                new_index[n] = (off + delta, usize, psize, flag)
                src.seek(off)
                out.write(src.read(psize))
            pos = off + psize
        src.seek(pos)
        out.write(src.read())                       # bytes after the last entry
    # Empty entries keep pointing at the same place relative to their neighbours.
    for n, (off, usize, psize, flag) in enumerate(index):
        if not psize:
            shift = 0
            for start, d in shifts:
                if off >= start:
                    shift = d
                else:
                    break
            new_index[n] = (off + shift, usize, psize, flag)
    with open(out_idx_path, 'wb') as f:
        for rec in new_index:
            f.write(struct.pack('<4Q', *rec))
    return new_index

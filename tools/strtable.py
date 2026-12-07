# Parser and builder for the game's string tables (magic 00 19 12 16).
# Layout: 0x40-byte header (magic, record count, record size, zeros), fixed-size records, then a pool of
# zero-terminated strings. String fields inside a record are u32 offsets relative to the pool start.
# Which u32 positions of a record are string offsets differs from file to file (two files with the same
# record size can have different layouts), so the caller passes the positions for the file at hand.
# They are derived once by diffing the original archive against the translated one (see p5s_fields.json).
import struct

MAGIC = bytes.fromhex('00191216')
HEADER = 0x40


class StringTable:
    def __init__(self, data, fields):
        if data[:4] != MAGIC:
            raise ValueError('not a string table')
        self.header = data[:HEADER]
        self.count, self.rec_size = struct.unpack_from('<II', data, 4)
        self.fields = list(fields)
        base = HEADER + self.count * self.rec_size
        self.records = [bytearray(data[HEADER + r * self.rec_size:HEADER + (r + 1) * self.rec_size]) for r in range(self.count)]
        pool = data[base:]
        # Split the pool into zero-terminated strings; a tail without a terminator is kept as is.
        self.strings, self.starts, pos = [], {}, 0
        while pos < len(pool):
            end = pool.find(b'\0', pos)
            if end < 0:
                break
            self.starts[pos] = len(self.strings)
            self.strings.append(pool[pos:end])
            pos = end + 1
        self.tail = pool[pos:]
        # refs[r][k] = index of the string that field k of record r points at
        self.refs = []
        for rec in self.records:
            row = []
            for k in self.fields:
                off = struct.unpack_from('<I', rec, k)[0]
                if off not in self.starts:
                    raise ValueError('field %d points inside a string (offset %d)' % (k, off))
                row.append(self.starts[off])
            self.refs.append(row)

    def build(self):
        new_starts, pos = [], 0
        for s in self.strings:
            new_starts.append(pos)
            pos += len(s) + 1
        out = bytearray(self.header)
        for rec, row in zip(self.records, self.refs):
            rec = bytearray(rec)
            for k, idx in zip(self.fields, row):
                struct.pack_into('<I', rec, k, new_starts[idx])
            out += rec
        for s in self.strings:
            out += s + b'\0'
        out += self.tail
        return bytes(out)

# Read-only reader for a Koei Tecmo LINKDATA pair (IDX + BIN).
# IDX: 32-byte records (offset, unpacked size, packed size, compressed flag), all u64 little-endian.
# Compressed entries: u32 chunk size, u32 chunk count, u32 unpacked size, u32[count] packed chunk sizes,
# then, aligned to 0x80, each chunk as u32 zlib length + zlib stream, again aligned to 0x80.
import struct, zlib

ALIGN = 0x80


def read_index(idx_path):
    b = open(idx_path, 'rb').read()
    return [struct.unpack_from('<4Q', b, i) for i in range(0, len(b) - 31, 32)]


def unpack_entry(raw, unpacked_size):
    chunk_size, count, total = struct.unpack_from('<3I', raw, 0)
    sizes = struct.unpack_from('<%dI' % count, raw, 12)
    pos = (12 + 4 * count + ALIGN - 1) // ALIGN * ALIGN
    out = bytearray()
    for packed in sizes:
        zlen = struct.unpack_from('<I', raw, pos)[0]
        out += zlib.decompress(raw[pos + 4:pos + 4 + zlen])
        pos = (pos + packed + ALIGN - 1) // ALIGN * ALIGN
    return bytes(out[:unpacked_size or total])


def unscramble(data, file_id):
    """Per-file XOR scrambling of the PC release (algorithm as documented in the open-source Cethleann tool)."""
    M = 0xFFFFFFFF
    seed = (file_id + 0x7F6BA458) & M
    s = [(0x6C078965 * (seed ^ (seed >> 30))) & M]
    for i in range(1, 4):
        s.append((0x6C078965 * (s[i - 1] ^ (s[i - 1] >> 30)) + i) & M)

    def nxt():
        t = (s[0] ^ (s[0] << 11)) & M
        s[0], s[1], s[2] = s[1], s[2], s[3]
        s[3] = (s[3] ^ t ^ ((t ^ (s[3] >> 11)) >> 8)) & M
        return s[3]

    out = bytearray(data)
    size, i = len(out), 0
    while i < size:
        shift = 1 if (size - i >= 2 and nxt() & 1) else 0
        r = nxt()
        out[i] ^= r & 0xFF
        out[i + shift] ^= (r >> 8) & 0xFF
        i += shift + 1
    return bytes(out)


class LinkData:
    def __init__(self, idx_path, bin_path):
        self.entries = read_index(idx_path)
        self.f = open(bin_path, 'rb')
        self.f.seek(0, 2)
        self.size = self.f.tell()

    def raw(self, i):
        off, usize, psize, flag = self.entries[i]
        self.f.seek(off)
        return self.f.read(psize)

    def data(self, i):
        off, usize, psize, flag = self.entries[i]
        raw = self.raw(i)
        return unpack_entry(raw, usize) if flag else raw

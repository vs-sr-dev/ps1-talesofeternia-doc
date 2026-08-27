"""Which bytes of the preloaded dictionary does the packer actually reach?

The PlayStation dialect of the block codec seeds its 4,096-byte ring with
3,840 synthetic bytes before reading a token: 2,048 bytes of `(i, 0x00)` pairs
at `0x0000`, 1,792 bytes of `(i, 0xFF)` pairs at `0x0800`, zeros up to the
cursor, and whatever was on the stack above it.  Whether the packer uses that
is a separate question from whether the decoder builds it.

This decodes blocks while recording, for every ring address, whether it was
read before anything had written to it in this block -- a genuine read of the
preload rather than of the block's own output.  It reports the histogram by
region.

    python tools/preload_use.py EXE ISODIR [--arc M.D] [--maps N]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tales_block
import toe_arc
import toe_index

RING = 4096

ARCHIVES = {
    'M.D': ('DAT/M.D', 'exe'),
    'B.D': ('DAT/B.D', 'bb'),
    'F.D': ('FIELD/F.D', 'exe'),
    'A.D': ('SG/A.D', 'exe'),
}

# The zero loop clears 0x0000..cursor-1 and the preload then overwrites
# 0x0000..0x0EFF; method 1's cursor is 0x0FEE and method 3's is 0x0FEF, so the
# zeroed tail is one byte longer for method 3.  Reads at or above a block's own
# cursor are counted separately, because those bytes are never initialised at
# all and a block that read them would decode differently on every call.
REGIONS = [
    ('(i, 0x00) pairs', 0x0000, 0x0800),
    ('(i, 0xFF) pairs', 0x0800, 0x0F00),
    ('zeroed tail, below the cursor', 0x0F00, 0x1000),
]


def trace(src, kind, hits, above=None):
    """Decode one stream, marking preload bytes that are read before write."""
    ring = tales_block.preload(tales_block.PSX)
    written = bytearray(RING)
    pos = tales_block.cursor_start(tales_block.PSX, kind)
    start = pos
    out = 0
    i, n, flags, bits = 0, len(src), 0, 0
    while i < n:
        if bits == 0:
            flags = src[i]
            i += 1
            bits = 8
        bit = flags & 1
        flags >>= 1
        bits -= 1
        if bit:
            if i >= n:
                break
            ring[pos] = src[i]
            written[pos] = 1
            pos = (pos + 1) & (RING - 1)
            out += 1
            i += 1
            continue
        if i + 1 >= n:
            break
        b0, b1 = src[i], src[i + 1]
        i += 2
        length_code, other = b1 & 0x0F, b1 >> 4
        if kind == 'run' and length_code == 0x0F:
            if other:
                count, value = other + 3, b0
            else:
                if i >= n:
                    break
                count, value = b0 + 19, src[i]
                i += 1
            for _ in range(count):
                ring[pos] = value
                written[pos] = 1
                pos = (pos + 1) & (RING - 1)
                out += 1
            continue
        source = b0 | (other << 8)
        for k in range(length_code + 3):
            a = (source + k) & (RING - 1)
            if not written[a]:
                hits[a] += 1
                if above is not None and a >= start:
                    above[0] += 1
            c = ring[a]
            ring[pos] = c
            written[pos] = 1
            pos = (pos + 1) & (RING - 1)
            out += 1
    return out


def main(argv):
    exe, root = argv[0], argv[1]
    only = argv[argv.index('--arc') + 1] if '--arc' in argv else None
    cap = int(argv[argv.index('--maps') + 1]) if '--maps' in argv else 0

    hits = [0] * RING
    above = [0]
    blocks = 0
    touched_blocks = 0
    for name, (rel, src) in ARCHIVES.items():
        if only and name != only:
            continue
        buf = open(os.path.join(root, rel), 'rb').read()
        index = (toe_index.load_bb(os.path.join(root, 'DAT/B.B'))
                 if src == 'bb' else toe_index.load(exe, name))
        if cap:
            index = index[:cap + 1]
        for i in range(len(index) - 1):
            a, b = index[i], index[i + 1]
            if a >= b:
                continue
            for path, kind, s, e in toe_arc.walk(buf, a, b, maxdepth=8):
                if kind != 'block':
                    continue
                m, pk, un = tales_block.header(buf, s)
                if m == 0:
                    continue
                before = sum(hits)
                trace(buf[s + 9:s + 9 + pk],
                      'run' if m == 3 else 'lzss', hits, above)
                blocks += 1
                if sum(hits) != before:
                    touched_blocks += 1

    total = sum(hits)
    print('%d compressed blocks, %d of them (%.1f%%) read the preloaded '
          'dictionary at least once' % (blocks, touched_blocks,
                                        100.0 * touched_blocks / max(blocks, 1)))
    print('%s preload byte reads in total\n' % format(total, ','))
    print('%-36s %-15s %12s %8s  %s'
          % ('region', 'range', 'reads', 'share', 'distinct addresses used'))
    for label, lo, hi in REGIONS:
        n = sum(hits[lo:hi])
        d = sum(1 for x in hits[lo:hi] if x)
        print('%-36s 0x%04X-0x%04X %12s %7.2f%%  %d of %d'
              % (label, lo, hi - 1, format(n, ','),
                 100.0 * n / max(total, 1), d, hi - lo))
    print('\nreads at or above the block\'s own write cursor, which the '
          'decoder never initialises: %d' % above[0])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""Find the compiled-in tables in a PlayStation executable.

The four archive indices, the resource table's id column and the font's
interval tables are all runs of ascending 32-bit values.  So is a good deal of
ordinary code and data, so this is a sieve rather than an oracle: it reports
every maximal run of strictly ascending `u32` at least `--min` entries long,
and leaves the identification to whoever reads it.

The runs worth knowing about on this disc, and what they are:

    0x001174  904 entries, last 0x0AA90024  the DAT/M.D index      (exact)
    0x001F94   59 entries, last 0x00C0326C  the SG/A.D index       (exact)
    0x0B3160   31 entries, last 0x01A4F000  the FIELD/F.D index    (exact)
    0x097B60  the first of four runs that together are 1290 entries --
              a STALE copy of DAT/B.B, broken here into runs because it
              contains repeated values where a member is empty

"last" being the size of the archive the table addresses, which is how the
first three were identified.  `toe_index.py` reads all four properly.

Usage:
    python tools/exe_tables.py FILE [--min N] [--base 0x80010000]
"""

import os
import struct
import sys

TEXT_OFF = 0x800


def runs(buf, minlen=16, maxdelta=1 << 28):
    out = []
    n = len(buf) // 4
    w = struct.unpack('<%dI' % n, buf[:n * 4])
    i = 0
    while i < n - 1:
        j = i
        while j + 1 < n and w[j] < w[j + 1] <= w[j] + maxdelta:
            j += 1
        if j - i + 1 >= minlen:
            out.append((i * 4, j - i + 1, w[i], w[j]))
            i = j + 1
        else:
            i += 1
    return out


def main(argv):
    path = argv[0]
    minlen = int(argv[argv.index('--min') + 1]) if '--min' in argv else 16
    base = int(argv[argv.index('--base') + 1], 0) if '--base' in argv else None
    buf = open(path, 'rb').read()
    name = os.path.basename(path)
    for off, cnt, lo, hi in runs(buf, minlen):
        va = ''
        if base is not None and off >= TEXT_OFF:
            va = '  va 0x%08X' % (base + off - TEXT_OFF)
        print('%-24s off=0x%06X  n=%-6d  first=0x%08X  last=0x%08X%s'
              % (name, off, cnt, lo, hi, va))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

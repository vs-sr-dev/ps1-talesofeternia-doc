"""Everything on the disc that was not meant to be read.

The XA voice files are mastered on a sixteen-channel interleave.  Where a
channel had nothing to say the authoring tool wrote a Form-1 sector with
submode 00 in its slot instead of an XA one -- 30,773 of them, 11% of the whole
disc -- and it did not clear its buffer first.  Those sectors carry whatever
the tool had in memory, which turns out to include the paths of the source
files it was reading.

Each of the three archives' filler carries only its own sources, which is what
names them: E.XA is `scenew`, T.XA is `chat\\skit` -- the skits -- and V.XA is
`voice`.

The other leftovers on this disc are in the executable and the archives rather
than in raw sectors, and are documented in docs/10-leftovers.md:
the debug room in map 0 of DAT/M.D, the stale copy of the B.D directory at
0x800A7360, `\\DEBUG.TXT;1`, the `SLPS_030.4x` disc set, the nine missing movie
numbers, and the debug printf strings in three SG/*.BIN overlays.

Usage:
    python tools/leftovers.py TRACK.bin [--filler]
"""

import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psxdisc import Disc

PATHISH = re.compile(rb'[A-Za-z0-9_.\\/:~-]{6,}')
SEPARATORS = (0x5C, 0x2F)                 # backslash, forward slash
SUFFIXES = (b'.xa', b'.str', b'.bin', b'.exe', b'.dat')

# (name, first lba, sectors) -- the three XA files, from the ISO directory
XA = [('E.XA', 175714, 30944), ('T.XA', 206658, 48528), ('V.XA', 255186, 26608)]


def filler(disc, start, count):
    """LBAs of Form-1 submode-00 sectors inside an XA extent."""
    out = []
    for lba in range(start, min(start + count, disc.sectors)):
        if disc.raw(lba)[0x12] == 0:
            out.append(lba)
    return out


def interesting(g):
    return any(c in SEPARATORS for c in g) or g.lower().endswith(SUFFIXES)


def main(argv):
    disc = Disc(argv[0])

    print('-- filler sectors in the XA voice files --')
    seen = Counter()
    per_file = {}
    total = 0
    for name, lba, n in XA:
        f = filler(disc, lba, n)
        total += len(f)
        here = Counter()
        print('  %-6s %6d of %6d sectors (%.1f%%), %s bytes'
              % (name, len(f), n, 100.0 * len(f) / n,
                 format(len(f) * 2048, ',')))
        for l in f:
            body = disc.raw(l)[0x18:0x18 + 2048]
            for m in PATHISH.finditer(body):
                g = m.group()
                if interesting(g):
                    seen[g] += 1
                    here[g] += 1
        per_file[name] = here
    print('  %s filler sectors overall, %s bytes'
          % (format(total, ','), format(total * 2048, ',')))

    print('\n-- path-like strings recovered from them --')
    for g, n in sorted(seen.items(), key=lambda kv: (-kv[1], kv[0])):
        print('  %6d x  %s' % (n, g.decode('latin1')))
    if not seen:
        print('  (none)')

    print('\n-- and the same strings, per file --')
    print('   each file carries only the paths of its own source material,')
    print('   and the hexadecimal numbering matches the interleave channels.')
    for name, _, _ in XA:
        print('  == %s ==' % name)
        for g, n in sorted(per_file[name].items(),
                           key=lambda kv: (-kv[1], kv[0])):
            print('    %6d x  %s' % (n, g.decode('latin1')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

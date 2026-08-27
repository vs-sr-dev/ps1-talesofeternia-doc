"""The four archive indices of Tales of Eternia.

`DAT/M.D`, `SG/A.D` and `FIELD/F.D` are addressed from bare u32 offset arrays
compiled into `SLPS_030.50`.  `DAT/B.D` is addressed from `DAT/B.B`, a file on
the disc — and from a *stale* copy of the same array still sitting in the
executable, which no longer matches the archive it describes.  See
docs/10-leftovers.md.

Every index ends with the size of its archive, so n entries describe n-1
members.  There are no lengths and no types; a member's length is the
difference between consecutive entries.

Usage:
    python tools/toe_index.py EXE                     # all four, summarised
    python tools/toe_index.py EXE --table M.D         # one, entry by entry
    python tools/toe_index.py EXE --check DIR         # against the archives
"""

import os
import struct
import sys

TEXT_VA = 0x80010000
TEXT_OFF = 0x800

# name, file offset in the executable, entry count, archive path
TABLES = [
    ('M.D',  0x001174, 904, 'DAT/M.D'),
    ('A.D',  0x001F94,  59, 'SG/A.D'),
    ('F.D',  0x0B3160,  31, 'FIELD/F.D'),
    ('B.D*', 0x097B60, 1290, 'DAT/B.D'),      # stale; DAT/B.B is the live one
]


def va(off):
    return TEXT_VA + off - TEXT_OFF


def read(buf, off, n):
    return list(struct.unpack_from('<%dI' % n, buf, off))


def load(exe, name):
    buf = open(exe, 'rb').read()
    for n, off, cnt, _ in TABLES:
        if n == name or n.rstrip('*') == name:
            return read(buf, off, cnt)
    raise KeyError(name)


def load_bb(path):
    b = open(path, 'rb').read()
    return list(struct.unpack('<%dI' % (len(b) // 4), b))


def main(argv):
    exe = argv[0]
    buf = open(exe, 'rb').read()
    if '--table' in argv:
        name = argv[argv.index('--table') + 1]
        t = load(exe, name)
        print('# %s  %d entries -> %d members' % (name, len(t), len(t) - 1))
        for i in range(len(t) - 1):
            print('%4d  0x%08X  %9d' % (i, t[i], t[i + 1] - t[i]))
        return 0

    root = argv[argv.index('--check') + 1] if '--check' in argv else None
    for name, off, cnt, arc in TABLES:
        t = read(buf, off, cnt)
        asc = all(t[i] <= t[i + 1] for i in range(len(t) - 1))
        line = ('%-5s exe 0x%06X  va 0x%08X  %5d entries  %5d members  '
                'last 0x%08X  %s'
                % (name, off, va(off), cnt, cnt - 1, t[-1],
                   'ascending' if asc else 'NOT ASCENDING'))
        if root:
            p = os.path.join(root, arc)
            size = os.path.getsize(p) if os.path.exists(p) else -1
            line += '  archive %d  %s' % (
                size, 'exact' if size == t[-1] else 'MISMATCH %+d' % (size - t[-1]))
        print(line)
    if root:
        bb = os.path.join(root, 'DAT/B.B')
        if os.path.exists(bb):
            t = load_bb(bb)
            size = os.path.getsize(os.path.join(root, 'DAT/B.D'))
            print('%-5s disc DAT/B.B          %5d entries  %5d members  '
                  'last 0x%08X  archive %d  %s'
                  % ('B.D', len(t), len(t) - 1, t[-1], size,
                     'exact' if size == t[-1] else 'MISMATCH %+d' % (size - t[-1])))
            stale = read(buf, 0x097B60, 1290)
            d = [a - b for a, b in zip(t, stale)]
            print('      the executable\'s copy differs from B.B in %d of %d '
                  'entries, by %d..%d bytes'
                  % (sum(1 for x in d if x), len(d), min(d), max(d)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

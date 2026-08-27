"""Recover the Shift-JIS script from the archives.

The story text is not in a file of its own.  Every map in `DAT/M.D` carries a
data container among its members, and the strings sit inside it as plain
Shift-JIS, NUL-terminated, mixed in with the map's own structures.  The same
is true of the menu and item pools in `DAT/*.BIN`, which are not compressed at
all.

A run is accepted as text when it decodes as Shift-JIS, is at least `--min`
characters long, contains at least one character that is not ASCII, and is
followed by a NUL -- the strings really are NUL-terminated, and requiring the
terminator is what keeps MIPS code and 4bpp pixels out of the corpus.  It is
still a heuristic, and the counts below should be read as a floor.  `--loose`
drops the terminator requirement.

    python tools/toe_text.py EXE ISODIR                # census over M.D
    python tools/toe_text.py EXE ISODIR --map 450      # dump one map
    python tools/toe_text.py FILE --raw                # any uncompressed file
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tales_block
import toe_arc
import toe_index

# Shift-JIS: two-byte lead 81-9F / E0-EF, single-byte half-width A1-DF, ASCII
RUN = re.compile(rb'(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]'
                 rb'|[\xa1-\xdf]|[\x20-\x7e]){2,}')


def strings(buf, minlen=3, terminated=True):
    out = []
    for m in RUN.finditer(buf):
        raw = m.group()
        if terminated and not (m.end() < len(buf) and buf[m.end()] == 0):
            continue
        try:
            t = raw.decode('shift_jis')
        except UnicodeDecodeError:
            continue
        if len(t) < minlen:
            continue
        if all(ord(c) < 128 for c in t):
            continue
        out.append((m.start(), t))
    return out


def map_strings(buf, index, i, minlen=3, terminated=True):
    a, b = index[i], index[i + 1]
    found = []
    for path, kind, s, e in toe_arc.walk(buf, a, b, maxdepth=8):
        if kind != 'block':
            continue
        m, pk, un = tales_block.header(buf, s)
        if m == 0:
            data = bytes(buf[s + 9:s + 9 + un])
        else:
            data = tales_block.unpack_stream(
                buf[s + 9:s + 9 + pk], tales_block.PSX,
                'run' if m == 3 else 'lzss')
        if data[:4] == b'\x10\x00\x00\x00':      # a TIM is pixels, not text
            continue
        for off, t in strings(data, minlen, terminated):
            found.append((path, off, t))
    return found


def main(argv):
    if '--raw' in argv:
        buf = open(argv[0], 'rb').read()
        mn = int(argv[argv.index('--min') + 1]) if '--min' in argv else 3
        s = strings(buf, mn, '--loose' not in argv)
        for off, t in s:
            print('0x%06X  %s' % (off, t))
        print('\n%d strings' % len(s))
        return 0

    exe, root = argv[0], argv[1]
    buf = open(os.path.join(root, 'DAT/M.D'), 'rb').read()
    index = toe_index.load(exe, 'M.D')
    mn = int(argv[argv.index('--min') + 1]) if '--min' in argv else 3

    if '--map' in argv:
        i = int(argv[argv.index('--map') + 1])
        for path, off, t in map_strings(buf, index, i, mn, '--loose' not in argv):
            print('%-8s 0x%06X  %s' % (path, off, t))
        return 0

    total = 0
    chars = 0
    withtext = 0
    print('# map   strings   characters')
    for i in range(len(index) - 1):
        s = map_strings(buf, index, i, mn, '--loose' not in argv)
        if s:
            withtext += 1
        total += len(s)
        chars += sum(len(t) for _, _, t in s)
        if s:
            print('%5d %9d %12d' % (i, len(s), sum(len(t) for _, _, t in s)))
    print('\n%d of %d maps carry text, %s strings, %s characters'
          % (withtext, len(index) - 1, format(total, ','), format(chars, ',')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

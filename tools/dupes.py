"""How much of an archive is the same bytes over again.

Walks every member of an indexed archive, hashes each codec block's packed
stream, and reports how much of the archive is occupied by blocks that appear
more than once.  Nothing is decoded: two identical packed streams are the same
block, and the packer is deterministic enough that the converse holds too
across the corpora checked here.

    python tools/dupes.py EXE ISODIR [--arc M.D] [--top N] [--positions]
"""

import hashlib
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tales_block
import toe_arc
import toe_index

ARCHIVES = [
    ('M.D', 'DAT/M.D', 'exe'),
    ('B.D', 'DAT/B.D', 'bb'),
    ('F.D', 'FIELD/F.D', 'exe'),
    ('A.D', 'SG/A.D', 'exe'),
]


def census(buf, index):
    """digest -> (count, packed size, unpacked size, [(member, path)])"""
    seen = defaultdict(lambda: [0, 0, 0, []])
    for i in range(len(index) - 1):
        a, b = index[i], index[i + 1]
        if a >= b:
            continue
        for path, kind, s, e in toe_arc.walk(buf, a, b, maxdepth=8):
            if kind != 'block':
                continue
            m, pk, un = tales_block.header(buf, s)
            h = hashlib.sha1(buf[s:s + 9 + pk]).digest()
            r = seen[h]
            r[0] += 1
            r[1] = pk + 9
            r[2] = un
            if len(r[3]) < 8:
                r[3].append((i, path))
    return seen


def main(argv):
    exe, root = argv[0], argv[1]
    only = argv[argv.index('--arc') + 1] if '--arc' in argv else None
    top = int(argv[argv.index('--top') + 1]) if '--top' in argv else 12

    for name, rel, src in ARCHIVES:
        if only and name != only:
            continue
        buf = open(os.path.join(root, rel), 'rb').read()
        index = (toe_index.load_bb(os.path.join(root, 'DAT/B.B'))
                 if src == 'bb' else toe_index.load(exe, name))
        seen = census(buf, index)
        blocks = sum(v[0] for v in seen.values())
        bytes_all = sum(v[0] * v[1] for v in seen.values())
        bytes_uni = sum(v[1] for v in seen.values())
        print('%s: %s blocks, %s distinct (%.1f%%)'
              % (name, format(blocks, ','), format(len(seen), ','),
                 100.0 * len(seen) / max(blocks, 1)))
        print('   %s bytes of packed block, %s of it distinct -- %s bytes '
              '(%.1f%%) are a block that also occurs elsewhere'
              % (format(bytes_all, ','), format(bytes_uni, ','),
                 format(bytes_all - bytes_uni, ','),
                 100.0 * (bytes_all - bytes_uni) / max(bytes_all, 1)))
        print('   archive is %s bytes; duplication accounts for %.1f%% of it'
              % (format(len(buf), ','),
                 100.0 * (bytes_all - bytes_uni) / len(buf)))
        rep = sorted(seen.values(), key=lambda v: -v[0] * v[1])[:top]
        if rep:
            print('   %-8s %-10s %-12s %-12s  first seen at'
                  % ('copies', 'packed', 'unpacked', 'total'))
            for cnt, pk, un, where in rep:
                if cnt < 2:
                    continue
                print('   %-8d %-10s %-12s %-12s  member %d %s'
                      % (cnt, format(pk, ','), format(un, ','),
                         format(cnt * pk, ','), where[0][0], where[0][1]))
        print()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

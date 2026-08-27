"""The Tales of Eternia container.

Two shapes, and they are the same shape read two ways.

*Index* — a bare array of u32 byte offsets with no header.  Entry n-1 is the
end of the last member, so an index of n entries describes n-1 members.  The
executable carries three of these (`M.D`, `A.D`, `F.D`); `B.D`'s lives on the
disc as `DAT/B.B`.

*Container* — `u32 count` followed by a member table, all offsets relative to
the container's own first byte.  There are two layouts and the count field
does not say which:

    offsets   u32 offset[count]                first == 4 + 4 * count
    pairs     {u32 offset, u32 length}[count]  first == 4 + 8 * count

`first == 4 + n * count` is the whole of the self-check: no magic, no types.
In the *offsets* layout the last member runs to the end of whatever the
container was handed; in the *pairs* layout every member states its own
length, and consecutive members are 4-byte aligned.

`DAT/M.D` uses the offsets layout throughout, `DAT/B.D` the pairs layout.
Both appear in the same build, and nothing in a container header distinguishes
them but the arithmetic.

Containers nest.  A member is a container if it passes the check and its
offsets stay inside it; otherwise it is a block (nine-byte codec header,
method 0/1/3) or raw bytes.

Usage:
    python tools/toe_arc.py FILE [--at OFF] [--len N] [--recurse] [--depth N]
"""

import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tales_block

METHODS = (0, 1, 3)


def layout(buf, off, end):
    """'offsets', 'pairs' or None for the header at off."""
    if off + 8 > end:
        return None
    count = struct.unpack_from('<I', buf, off)[0]
    if not 1 <= count <= 4096:
        return None
    first = struct.unpack_from('<I', buf, off + 4)[0]

    if first == 4 + 4 * count and off + 4 + 4 * count <= end:
        offs = [x for x in struct.unpack_from('<%dI' % count, buf, off + 4) if x]
        if all(offs[i] <= offs[i + 1] for i in range(len(offs) - 1)) \
           and off + offs[-1] <= end:
            return 'offsets'

    if first == 4 + 8 * count and off + 4 + 8 * count <= end:
        v = struct.unpack_from('<%dI' % (2 * count), buf, off + 4)
        ok = True
        for i in range(count):
            o, ln = v[2 * i], v[2 * i + 1]
            if off + o + ln > end:
                ok = False
                break
            if i and o < v[2 * i - 2]:
                ok = False
                break
        if ok:
            return 'pairs'
    return None


def is_container(buf, off, end):
    return layout(buf, off, end) is not None


def members(buf, off, end):
    """[(start, stop)] of one container's members, absolute."""
    count = struct.unpack_from('<I', buf, off)[0]
    kind = layout(buf, off, end)
    out = []
    if kind == 'pairs':
        v = struct.unpack_from('<%dI' % (2 * count), buf, off + 4)
        for i in range(count):
            out.append((off + v[2 * i], off + v[2 * i] + v[2 * i + 1]))
        return out
    offs = list(struct.unpack_from('<%dI' % count, buf, off + 4))
    for i, o in enumerate(offs):
        if o == 0:                       # an absent slot, not a member at 0
            out.append((off, off))
            continue
        stop = end
        for j in range(i + 1, count):    # the next slot that is present
            if offs[j]:
                stop = off + offs[j]
                break
        out.append((off + o, stop))
    return out


def is_block(buf, off, end):
    """True if the bytes at off are a plausible codec header."""
    if off + 9 > end:
        return False
    if buf[off] not in METHODS:
        return False
    packed, unpacked = struct.unpack_from('<II', buf, off + 1)
    if buf[off] == 0:
        return 0 < unpacked and off + 9 + unpacked <= end
    if not 4 <= packed <= 0x1000000 or not 4 <= unpacked <= 0x1000000:
        return False
    if unpacked < packed:
        return False
    return off + 9 + packed <= end


def classify(buf, off, end):
    if is_container(buf, off, end):
        return 'container'
    if is_block(buf, off, end):
        return 'block'
    return 'raw'


def walk(buf, off, end, depth=0, maxdepth=8, path='/'):
    """Yield (path, kind, start, stop) depth-first."""
    kind = classify(buf, off, end)
    yield path, kind, off, end
    if kind == 'container' and depth < maxdepth:
        for i, (a, b) in enumerate(members(buf, off, end)):
            if a >= b:
                yield path + '%d/' % i, 'empty', a, b
                continue
            for r in walk(buf, a, b, depth + 1, maxdepth, path + '%d/' % i):
                yield r


def main(argv):
    path = argv[0]
    buf = open(path, 'rb').read()
    off = int(argv[argv.index('--at') + 1], 0) if '--at' in argv else 0
    end = off + int(argv[argv.index('--len') + 1], 0) if '--len' in argv else len(buf)
    maxdepth = int(argv[argv.index('--depth') + 1]) if '--depth' in argv else (
        8 if '--recurse' in argv else 1)
    tally = {}
    for p, kind, a, b in walk(buf, off, end, maxdepth=maxdepth):
        tally[kind] = tally.get(kind, 0) + 1
        note = ''
        if kind == 'block':
            m, pk, un = tales_block.header(buf, a)
            note = 'method %d  %d -> %d  (%.2fx)' % (m, pk, un, un / max(pk, 1))
        elif kind == 'container':
            note = '%d members, %s' % (struct.unpack_from('<I', buf, a)[0], layout(buf, a, b))
        print('%-24s %-10s 0x%08X..0x%08X  %8d  %s'
              % (p, kind, a, b, b - a, note))
    print('\n' + '  '.join('%s=%d' % kv for kv in sorted(tally.items())))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""Decode every block Tales of Eternia can address, and check it.

Walks the four indexed archives from their indices, descends every container,
and decodes every codec block found at a leaf.  A block passes when the
decoder produces exactly the length its own header declares.

    python tools/verify.py EXE ISODIR              # everything
    python tools/verify.py EXE ISODIR --arc M.D    # one archive
    python tools/verify.py EXE ISODIR --control    # the negative control

--control repeats the sweep with three deliberately wrong dictionaries -- an
empty ring, the preload without its 0xFF half, and the cursor at zero -- and
counts how many decoded members still parse as something the console
recognises.  Lengths cannot tell those apart; structure can.
"""

import os
import struct
import sys
import time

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


def looks_structured(b):
    """Does a decoded member hold together as a TIM, all the way through?

    Not just the magic -- the magic is four literal bytes at the head of the
    stream and it survives any dictionary at all.  This walks the CLUT block
    and the image block and requires their self-declared lengths to tile the
    decoded buffer exactly and their rectangles to fit in video memory.  Those
    fields sit thousands of bytes into the output, where every byte has been
    through the ring.
    """
    if len(b) < 20 or b[:4] != b'\x10\x00\x00\x00':
        return False
    flags = struct.unpack_from('<I', b, 4)[0]
    if flags & ~0x0F:
        return False
    p = 8
    if flags & 8:                                    # CLUT block
        if p + 12 > len(b):
            return False
        ln, dx, dy, w, h = struct.unpack_from('<IHHHH', b, p)
        if ln != 12 + w * h * 2 or not (0 < w <= 256) or not (0 < h <= 512):
            return False
        if dx > 1024 or dy > 512:
            return False
        p += ln
    if p + 12 > len(b):                              # image block
        return False
    ln, dx, dy, w, h = struct.unpack_from('<IHHHH', b, p)
    if ln != 12 + w * h * 2 or not (0 < w <= 1024) or not (0 < h <= 512):
        return False
    if dx > 1024 or dy > 512:
        return False
    return p + ln == len(b)


def decode(buf, off, method, packed, unpacked, ring=None, cursor=None):
    if method == 0:
        return bytes(buf[off + 9:off + 9 + unpacked])
    kind = 'run' if method == 3 else 'lzss'
    if ring is None and cursor is None:
        return tales_block.unpack_stream(buf[off + 9:off + 9 + packed],
                                         tales_block.PSX, kind)
    return unpack_with(buf[off + 9:off + 9 + packed], kind, ring, cursor)


def unpack_with(src, kind, ring, cursor):
    """tales_block.unpack_stream with the dictionary forced."""
    r = bytearray(ring)
    pos = cursor if cursor is not None else tales_block.cursor_start(
        tales_block.PSX, kind)
    out = bytearray()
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
            r[pos] = src[i]
            pos = (pos + 1) & 4095
            out.append(src[i])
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
                r[pos] = value
                pos = (pos + 1) & 4095
                out.append(value)
            continue
        source = b0 | (other << 8)
        for k in range(length_code + 3):
            c = r[(source + k) & 4095]
            r[pos] = c
            pos = (pos + 1) & 4095
            out.append(c)
    return bytes(out)


def sweep(buf, index, ring=None, cursor=None, structure=False):
    """Decode every block under every member of one archive."""
    stat = dict(members=0, containers=0, blocks=0, raw=0, empty=0,
                packed=0, unpacked=0, bad=0, structured=0, methods={})
    for i in range(len(index) - 1):
        a, b = index[i], index[i + 1]
        if a >= b:
            stat['empty'] += 1
            continue
        stat['members'] += 1
        for path, kind, s, e in toe_arc.walk(buf, a, b, maxdepth=8):
            if kind == 'container':
                stat['containers'] += 1
            elif kind == 'raw':
                stat['raw'] += 1
            elif kind == 'block':
                m, pk, un = tales_block.header(buf, s)
                stat['methods'][m] = stat['methods'].get(m, 0) + 1
                stat['blocks'] += 1
                stat['packed'] += pk
                stat['unpacked'] += un
                out = decode(buf, s, m, pk, un, ring, cursor)
                if len(out) != un:
                    stat['bad'] += 1
                if structure and looks_structured(out):
                    stat['structured'] += 1
    return stat


def main(argv):
    exe, root = argv[0], argv[1]
    only = argv[argv.index('--arc') + 1] if '--arc' in argv else None
    control = '--control' in argv

    total = dict(blocks=0, packed=0, unpacked=0, bad=0, methods={})
    print('# archive  members  containers   blocks       packed        '
          'unpacked  ratio  bad')
    for name, rel, src in ARCHIVES:
        if only and name != only:
            continue
        path = os.path.join(root, rel)
        buf = open(path, 'rb').read()
        index = (toe_index.load_bb(os.path.join(root, 'DAT/B.B'))
                 if src == 'bb' else toe_index.load(exe, name))
        t = time.time()
        s = sweep(buf, index)
        print('%-9s %7d  %10d  %7d  %11d  %14d  %.2fx  %3d   (%.0fs)'
              % (name, s['members'], s['containers'], s['blocks'],
                 s['packed'], s['unpacked'],
                 s['unpacked'] / max(s['packed'], 1), s['bad'],
                 time.time() - t))
        for k in ('blocks', 'packed', 'unpacked', 'bad'):
            total[k] += s[k]
        for m, c in s['methods'].items():
            total['methods'][m] = total['methods'].get(m, 0) + c
    print('\n%d blocks, %s packed -> %s unpacked (%.2fx), %d disagreements'
          % (total['blocks'], format(total['packed'], ','),
             format(total['unpacked'], ','),
             total['unpacked'] / max(total['packed'], 1), total['bad']))
    print('methods: ' + '  '.join('%d=%d' % kv
                                  for kv in sorted(total['methods'].items())))

    if control:
        print('\n# negative control: the same sweep with the dictionary wrong')
        good = tales_block.preload(tales_block.PSX)
        empty = bytearray(4096)
        half = bytearray(4096)
        p = 0
        for i in range(256):
            half[p:p + 8] = bytes((i, 0, i, 0, i, 0, i, 0))
            p += 8
        variants = [
            ('correct preload', good, None),
            ('empty ring', empty, None),
            ('preload without the 0xFF half', half, None),
            ('correct preload, cursor at 0', good, 0),
        ]
        buf = open(os.path.join(root, 'DAT/M.D'), 'rb').read()
        index = toe_index.load(exe, "M.D")[:41]     # the first 40 maps
        for label, ring, cur in variants:
            s = sweep(buf, index, ring=ring, cursor=cur, structure=True)
            print('%-32s %5d blocks  %5d decode to a structure the console '
                  'knows' % (label, s['blocks'], s['structured']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

"""Where every image on the disc wants to live in video memory.

Every TIM carries the frame-buffer coordinates it is to be loaded at, for the
pixels and for the palette separately, so the whole VRAM layout can be read
off the assets without running the game.  This walks the archives, decodes
every block, keeps the ones that are TIMs, and reports the distinct
rectangles.

VRAM is 1024 x 512 sixteen-bit words.  A TIM's `w` is measured in words, so a
4bpp image is four pixels per word and an 8bpp image two.

    python tools/toe_vram.py EXE ISODIR [--arc M.D] [--rects out.csv]
"""

import os
import struct
import sys
from collections import Counter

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

PIXELS_PER_WORD = {0: 4, 1: 2, 2: 1, 3: 0}
BPP = {0: '4bpp', 1: '8bpp', 2: '16bpp', 3: '24bpp'}


def parse_tim(b):
    """(bpp code, clut rect or None, image rect) or None."""
    if len(b) < 20 or b[:4] != b'\x10\x00\x00\x00':
        return None
    flags = struct.unpack_from('<I', b, 4)[0]
    code = flags & 3
    p = 8
    clut = None
    if flags & 8:
        if p + 12 > len(b):
            return None
        ln, dx, dy, w, h = struct.unpack_from('<IHHHH', b, p)
        if ln < 12 or p + ln > len(b):
            return None
        clut = (dx, dy, w, h)
        p += ln
    if p + 12 > len(b):
        return None
    ln, dx, dy, w, h = struct.unpack_from('<IHHHH', b, p)
    if ln < 12 or p + ln > len(b) + 1:
        return None
    return code, clut, (dx, dy, w, h)


def main(argv):
    exe, root = argv[0], argv[1]
    only = argv[argv.index('--arc') + 1] if '--arc' in argv else None
    rects = Counter()
    cluts = Counter()
    tims = 0
    blocks = 0
    notim = 0

    for name, rel, src in ARCHIVES:
        if only and name != only:
            continue
        buf = open(os.path.join(root, rel), 'rb').read()
        index = (toe_index.load_bb(os.path.join(root, 'DAT/B.B'))
                 if src == 'bb' else toe_index.load(exe, name))
        for i in range(len(index) - 1):
            a, b = index[i], index[i + 1]
            if a >= b:
                continue
            for path, kind, s, e in toe_arc.walk(buf, a, b, maxdepth=8):
                if kind != 'block':
                    continue
                blocks += 1
                m, pk, un = tales_block.header(buf, s)
                if m == 0:
                    data = bytes(buf[s + 9:s + 9 + un])
                else:
                    data = tales_block.unpack_stream(
                        buf[s + 9:s + 9 + pk], tales_block.PSX,
                        'run' if m == 3 else 'lzss')
                t = parse_tim(data)
                if t is None:
                    notim += 1
                    continue
                tims += 1
                code, clut, img = t
                rects[(code,) + img] += 1
                if clut:
                    cluts[clut] += 1

    print('%d blocks, %d are TIM, %d are not' % (blocks, tims, notim))
    print('\n-- distinct image rectangles --')
    print('%-7s %6s %6s %6s %6s %8s %8s  %s'
          % ('format', 'x', 'y', 'w(wd)', 'h', 'px wide', 'bytes', 'copies'))
    for (code, dx, dy, w, h), n in sorted(rects.items()):
        print('%-7s %6d %6d %6d %6d %8d %8d  %d'
              % (BPP[code], dx, dy, w, h, w * PIXELS_PER_WORD.get(code, 1),
                 w * h * 2, n))
    print('\n%d distinct image rectangles, %d distinct CLUT rectangles'
          % (len(rects), len(cluts)))
    print('\n-- distinct CLUT rectangles --')
    for (dx, dy, w, h), n in sorted(cluts.items()):
        print('  (%4d,%4d) %4d x %-4d  %5d colours   %d copies'
              % (dx, dy, w, h, w * h, n))

    ys = sorted({r[2] for r in rects} | {c[1] for c in cluts})
    print('\n-- rows in use --')
    print('  image data at y = %s' % sorted({r[2] for r in rects}))
    print('  palettes  at y = %s' % sorted({c[1] for c in cluts}))
    print('  lowest y used: %d, highest y touched: %d'
          % (min(ys), max(max(r[2] + r[4] for r in rects),
                          max(c[1] + c[3] for c in cluts))))

    if '--rects' in argv:
        path = argv[argv.index('--rects') + 1]
        with open(path, 'w') as fh:
            fh.write('kind,format,x,y,w_words,h,copies\n')
            for (code, dx, dy, w, h), n in sorted(rects.items()):
                fh.write('image,%s,%d,%d,%d,%d,%d\n'
                         % (BPP[code], dx, dy, w, h, n))
            for (dx, dy, w, h), n in sorted(cluts.items()):
                fh.write('clut,,%d,%d,%d,%d,%d\n' % (dx, dy, w, h, n))
        print('\nwrote %s' % path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

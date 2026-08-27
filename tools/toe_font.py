"""The font, decoded.

Tales of Eternia carries its whole typeface inside the executable -- 3,426
glyphs in 54,816 bytes, in two arrays of identical 16-byte records:

    0x80099698   418 glyphs   punctuation, digits, Latin, hiragana, katakana
    0x8009B338  3008 glyphs   the kanji, Shift-JIS planes 0x88 to 0x98

    +0        u8    bit 7 = a flag; bits 0-6 = advance width, 2 to 11 pixels
    +1 .. +15       121 bits of 1bpp bitmap, LSB first within each byte,
                    eleven pixels per row, eleven rows.  The 121st bit -- the
                    bottom-right pixel -- has nowhere to live in fifteen bytes
                    and reads as clear.

The glyph is drawn right-aligned inside the eleven-pixel cell and the advance
byte says how far the cursor then moves, which is what makes the font
proportional: `i` has an advance of 2 and sits in column 8, `0` has an advance
of 6 and occupies columns 4 to 9.  Every kanji has an advance of 11.

Shift-JIS is turned into a glyph index by two tables of intervals, walked by
the routine at `0x800286xx`:

    u16  first Shift-JIS code of the interval
    u16  glyph index of that first code

    0x800995CC  13 intervals, then six unused slots   -> the 418-glyph array
    0x80099618  32 intervals, one per Shift-JIS
                half-row from 0x889F to 0x9840        -> the 3008-glyph array

so `index = base[i] + (sjis - start[i])`.  The kanji intervals cover
0x889F..0x989E without a gap: **the complete JIS X 0208 level 1 set and
nothing above it.**

Usage:
    python tools/toe_font.py EXE --glyph 0x889F     # one character
    python tools/toe_font.py EXE --table            # both interval tables
    python tools/toe_font.py EXE --census           # coverage and widths
    python tools/toe_font.py EXE --sample           # a page of glyphs
"""

import struct
import sys
from collections import Counter

TEXT_VA = 0x80010000
TEXT_OFF = 0x800
KANA_GLYPHS = 0x80099698
KANA_INTERVALS = 0x800995CC
KANJI_GLYPHS = 0x8009B338
KANJI_INTERVALS = 0x80099618
KANA_COUNT = 418
KANJI_COUNT = 3008
CELL = 11
ROWS = 11


def off(va):
    return va - TEXT_VA + TEXT_OFF


def intervals(buf, at, stop):
    out = []
    o = off(at)
    for _ in range(64):
        s, g = struct.unpack_from('<HH', buf, o)
        if s:
            out.append((s, g))
        o += 4
        if s == stop:
            break
    return out


def lookup(buf, sjis):
    """(glyph array base, index) for a Shift-JIS code, or None."""
    for at, stop, base in ((KANJI_INTERVALS, 0x9840, KANJI_GLYPHS),
                           (KANA_INTERVALS, 0x8380, KANA_GLYPHS)):
        iv = intervals(buf, at, stop)
        best = None
        for s, g in iv:
            if sjis >= s and (best is None or s > best[0]):
                best = (s, g)
        if best and (at != KANJI_INTERVALS or sjis <= 0x989E):
            if at == KANJI_INTERVALS and sjis < iv[0][0]:
                continue
            return base, best[1] + (sjis - best[0])
    return None


def glyph(buf, base, index):
    """(advance, flag, [row strings])."""
    o = off(base) + index * 16
    adv = buf[o] & 0x7F
    flag = (buf[o] >> 7) & 1
    bits = []
    for by in buf[o + 1:o + 16]:
        for i in range(8):
            bits.append((by >> i) & 1)
    bits.append(0)
    rows = [''.join('#' if bits[y * CELL + x] else '.' for x in range(CELL))
            for y in range(ROWS)]
    return adv, flag, rows


def main(argv):
    buf = open(argv[0], 'rb').read()

    if '--table' in argv:
        for label, at, stop, count in (
                ('kana / Latin, base 0x%08X' % KANA_GLYPHS,
                 KANA_INTERVALS, 0x8380, KANA_COUNT),
                ('kanji, base 0x%08X' % KANJI_GLYPHS,
                 KANJI_INTERVALS, 0x9840, KANJI_COUNT)):
            iv = intervals(buf, at, stop)
            print('-- %s : %d intervals, %d glyphs --' % (label, len(iv), count))
            for i, (s, g) in enumerate(iv):
                nxt = iv[i + 1][1] if i + 1 < len(iv) else count
                try:
                    ch = s.to_bytes(2, 'big').decode('shift_jis')
                except UnicodeDecodeError:
                    ch = '?'
                print('  0x%04X (%s)  index %5d   %3d characters'
                      % (s, ch, g, nxt - g))
            print()
        return 0

    if '--census' in argv:
        for label, base, count in (('kana / Latin', KANA_GLYPHS, KANA_COUNT),
                                   ('kanji', KANJI_GLYPHS, KANJI_COUNT)):
            w = Counter()
            blank = flagged = 0
            for i in range(count):
                adv, flag, rows = glyph(buf, base, i)
                w[adv] += 1
                flagged += flag
                if not any('#' in r for r in rows):
                    blank += 1
            print('%-12s 0x%08X  %5d glyphs  %s bytes  %d blank  %d flagged'
                  % (label, base, count, format(count * 16, ','),
                     blank, flagged))
            print('   advances: ' + ', '.join('%d px x%d' % kv
                                              for kv in sorted(w.items())))
        print('\nfont total: %d glyphs, %s bytes, 0x%08X .. 0x%08X'
              % (KANA_COUNT + KANJI_COUNT,
                 format((KANA_COUNT + KANJI_COUNT) * 16, ','),
                 KANA_GLYPHS, KANJI_GLYPHS + KANJI_COUNT * 16))
        return 0

    if '--glyph' in argv:
        code = int(argv[argv.index('--glyph') + 1], 0)
        hit = lookup(buf, code)
        if hit is None:
            print('0x%04X is not in the font' % code)
            return 1
        base, i = hit
        adv, flag, rows = glyph(buf, base, i)
        print('Shift-JIS 0x%04X -> array 0x%08X index %d, advance %d%s'
              % (code, base, i, adv, ', flagged' if flag else ''))
        for r in rows:
            print('  ' + r)
        return 0

    if '--sample' in argv:
        codes = [0x8140, 0x824F, 0x8260, 0x8281, 0x829F, 0x8340, 0x889F, 0x9640]
        for c in codes:
            base, i = lookup(buf, c)
            adv, flag, rows = glyph(buf, base, i)
            print('0x%04X  advance %d' % (c, adv))
            for r in rows:
                print('  ' + r)
            print()
        return 0

    print(__doc__)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

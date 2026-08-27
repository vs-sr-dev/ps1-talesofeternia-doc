"""Sony sequence and sample-bank inventory.

The music is stock SEQ (`pQES`) and the sample banks are stock VAB (`VABp`),
exactly as they were on the *Tales of Destiny* disc -- but they have moved.
Destiny kept its VAB headers inside the executable; Eternia keeps its SEQ
bank there instead and puts the VAB headers in `SG/A.D`.

SEQ header, big-endian:

    +0   4    'pQES'
    +4   u32  version (1)
    +8   u16  resolution, ticks per quarter note
    +10  u24  tempo, microseconds per quarter note
    +13  u16  rhythm (numerator, denominator as a power of two)
    +15       the event stream, ending with FF 2F 00

VAB header, little-endian:

    +0   4    'pBAV'  -- the little-endian long 0x56414270, i.e. "VABp"
    +4   u32  version
    +8   u32  bank id
    +12  u32  total size, header and body together
    +16  u16  reserved
    +18  u16  programs
    +20  u16  tones
    +22  u16  waveforms
    ...  the 2048-byte program table, 16 x 512-byte tone tables, 512 VAG sizes

Usage:
    python tools/toe_audio.py FILE [--seq] [--vab] [--at OFF]
"""

import os
import re
import struct
import sys


def seq_length(buf, off):
    """Walk one SEQ's event stream to its FF 2F 00 end marker."""
    i = off + 15
    n = len(buf)
    running = 0
    while i < n:
        # delta time, variable length
        while i < n and buf[i] & 0x80:
            i += 1
        if i >= n:
            return None
        i += 1
        if i >= n:
            return None
        b = buf[i]
        if b == 0xFF:
            if i + 2 < n and buf[i + 1] == 0x2F:
                return i + 3 - off
            if i + 1 < n and buf[i + 1] == 0x51:
                i += 6
                continue
            return None
        if b & 0x80:
            running = b
            i += 1
        else:
            b = running
        kind = b & 0xF0
        if kind in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
            i += 2
        elif kind in (0xC0, 0xD0):
            i += 1
        else:
            return None
    return None


def seqs(buf):
    out = []
    for m in re.finditer(b'pQES', buf):
        o = m.start()
        if o + 15 > len(buf):
            continue
        ver = struct.unpack_from('>I', buf, o + 4)[0]
        if ver != 1:
            continue
        res = struct.unpack_from('>H', buf, o + 8)[0]
        tempo = int.from_bytes(buf[o + 10:o + 13], 'big')
        num, den = buf[o + 13], buf[o + 14]
        out.append((o, res, tempo, num, den, seq_length(buf, o)))
    return out


def vabs(buf):
    out = []
    for m in re.finditer(b'pBAV', buf):
        o = m.start()
        if o + 32 > len(buf):
            continue
        ver, bid, size = struct.unpack_from('<III', buf, o + 4)
        progs, tones, waves = struct.unpack_from('<HHH', buf, o + 18)
        out.append((o, ver, bid, size, progs, tones, waves))
    return out


def main(argv):
    path = argv[0]
    buf = open(path, 'rb').read()
    base = int(argv[argv.index('--at') + 1], 0) if '--at' in argv else None
    want_seq = '--seq' in argv or '--vab' not in argv
    want_vab = '--vab' in argv or '--seq' not in argv

    if want_seq:
        s = seqs(buf)
        print('# %d SEQ in %s' % (len(s), os.path.basename(path)))
        print('#   offset       va   resolution     tempo   metre    length')
        span = 0
        for o, res, tempo, num, den, ln in s:
            va = '' if base is None else '0x%08X' % (base + o)
            print('  0x%06X  %10s  %5d ticks  %8d   %2d/%-2d  %8s'
                  % (o, va, res, tempo, num, 1 << den,
                     ln if ln is not None else '?'))
            if ln:
                span += ln
        got = sum(1 for x in s if x[5])
        print('\n  %d of %d parse to an end-of-track marker, %s bytes total'
              % (got, len(s), format(span, ',')))
        if s:
            lo, hi = s[0][0], s[-1][0] + (s[-1][5] or 0)
            print('  they occupy 0x%06X..0x%06X, %s bytes'
                  % (lo, hi, format(hi - lo, ',')))
            res = {}
            for x in s:
                res[x[1]] = res.get(x[1], 0) + 1
            print('  resolutions: ' + ', '.join('%d ticks x%d' % kv
                                                for kv in sorted(res.items())))

    if want_vab:
        v = vabs(buf)
        print('\n# %d VAB in %s' % (len(v), os.path.basename(path)))
        for o, ver, bid, size, progs, tones, waves in v:
            print('  0x%08X  version %d  id %d  size %s  %d programs  '
                  '%d tones  %d waveforms'
                  % (o, ver, bid, format(size, ','), progs, tones, waves))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

# 03 — The executable

`SLPS_030.50`, 794,624 bytes on the disc, 792,576 of them loaded. It is an
ordinary PS-EXE built with PSY-Q, and it is the only thing on the disc that
knows where anything else is.

Report: [`exe-map.txt`](../reports/exe-map.txt).

---

## 1. The header

```
entry pc0    0x80076630
gp0          0x00000000
text va      0x80010000 .. 0x800D1800   (792,576 bytes)
data va      0x00000000  (0)
bss  va      0x801FFFF0  (0)
sp           0x00000000  (0)
region       'Sony Computer Entertainment Inc. for Japan area'
```

The `data` and `bss` fields are zero, as they almost always are — PSY-Q folds
initialised data into `text` and lets the crt0 clear the bss itself. `SYSTEM.CNF`
supplies the stack:

```
BOOT  = cdrom:\SLPS_030.50;1
TCB   = 4
EVENT = 10
STACK = 801FFF00
```

Four task-control blocks and ten events: a small, conventional PSY-Q
configuration.

---

## 2. Boot

The entry point is the stock PSY-Q crt0, and reading it fixes the memory map
precisely:

```
80076630  lui   v0, 0x800D          ; v0 = 0x800D1538   __bss_start
80076634  addiu v0, v0, 5432
80076638  lui   v1, 0x8012          ; v1 = 0x80119240   __bss_end
8007663C  addiu v1, v1, -28096
80076640  sw    zero, 0(v0)         ; clear it, one word at a time
...
800766B0  lui   gp, 0x800D          ; gp = 0x800D0E0C
800766B4  addiu gp, gp, 3596
800766BC  jal   0x800766EC          ; heap init (BIOS A0 table)
800766D0  jal   0x80022CD4          ; main()
800766D8  break 0x1                 ; main() is not expected to return
```

So `main` is at **`0x80022CD4`**, `gp` is **`0x800D0E0C`**, and the bss runs
from **`0x800D1538` to `0x80119240`** — 293,640 bytes of it.

---

## 3. The memory map

```
0x80000000  ┬ BIOS kernel area
0x80010000  ┼ SLPS_030.50 text + data      792,576 bytes
            │   0x800105A0  the 58 file-name strings
            │   0x80010974  the M.D index, 904 entries
            │   0x80011794  the A.D index, 59 entries
            │   0x80022CD4  main()
            │   0x80023504  block codec, method 1
            │   0x80023690  block codec, method 3
            │   0x800238D4  the codec dispatcher
            │   0x8002BAA0  the disc-identification routine
            │   0x80076630  entry / crt0
            │   0x80099200  the font's glyph and width tables
            │   0x800A6FB0  the resource table, 58 x 16 bytes
            │   0x800A7360  a STALE copy of the B.D index  (see 10)
            │   0x800AACA4  284 SEQ, 58,813 bytes of them
            │   0x800C2960  the F.D index, 31 entries
0x800D1538  ┼ bss                          293,640 bytes
0x80119240  ┴
0x80119980  ── overlay slot A: the DAT/*.BIN menu overlays
0x8011E390  ── overlay slot B: FIELD/*.BIN, SG/*.BIN, DAT/N.BIN
            ┬ working memory: decode targets, map data, VRAM staging
0x801FFF00  ┴ stack top
0x80200000    end of RAM
```

The executable ends at `0x800D1800` and the bss ends at `0x80119240`; between
them the binary and its zeroed globals account for 1,086,016 bytes. Everything
above `0x8011E390` — nearly 900 KB — is the streaming working set.

Compare *Tales of Destiny*, whose 1,155,072-byte executable loaded at
`0x800A0000` and therefore occupied `0x800A0000`–`0x801B9000`, leaving under
300 KB. Eternia's build is **352 KB smaller and starts 576 KB lower**, and the
difference went straight into how much of a map can be resident at once.

---

## 4. Two overlay slots

Thirty-three `.BIN` files on the disc are not data. They are position-dependent
MIPS code, linked to a fixed address, read straight off the disc and jumped
into.

Their load addresses can be recovered without the loader: take every `j`/`jal`
target in the file (absolute, 26-bit), take every `addiu sp, sp, -N` function
prologue offset, and find the base `B` for which `target = B + prologue` most
often, subject to the file actually spanning the targets. That gives:

| Slot | Address | Files | Largest |
|---|---|---|---|
| A | `0x80119980` | `DAT/*.BIN` — the menu, status, world-map, item, monster-book and shop screens | `ST.BIN`, 16,452 bytes |
| B | `0x8011E390` | all 14 `FIELD/*.BIN`, all 8 `SG/*.BIN`, and `DAT/N.BIN` | `INFE.BIN`, 137,508 bytes |

Slot B resolves to `0x8011E390` for twenty-one of the twenty-three files that
use it, unambiguously. Slot A is less sharp — `WM.BIN` and `AS.BIN` pin it at
`0x80119980` exactly, the others have too few internal calls to separate the
candidates — but it is clearly a distinct, lower band, and it sits 1,856 bytes
above the end of the bss.

The two slots are 18,960 bytes apart, so a slot-A overlay can be resident while
a slot-B overlay runs. That is what you would want: a field script (`B`) and
the status menu (`A`) coexisting.

`FIELD/ORVS.BIN` and `FIELD/RACE.BIN` are the odd ones out — both begin with a
4-byte-aligned Shift-JIS string pool before the code (`ORVS` with the
world-map destination names, `RACE` with the race mini-game's pause menu), and
both open with the four bytes `GPS\0`. Nothing else on the disc has that
header and no code appears to check for it; see [99](99-open-questions.md).

---

## 5. The resource table

At `0x800A6FB0` there is an array of 58 sixteen-byte records:

```
u32  resource id
char *name         pointer to the ";1"-terminated ISO path
u32  0
u32  0
```

The ids are round decimal numbers, in blocks:

| Range | Count | Files |
|---|---:|---|
| 1 | 1 | `\DAT\B.D;1` |
| 1899 | 1 | `\DAT\B.B;1` |
| 2000 – 2013 | 14 | `\FIELD\F.D;1` and the thirteen `FIELD\*.BIN` |
| 2100 – 2108 | 9 | the eight `SG\*.BIN` and `\SG\A.D;1` |
| 3000 – 3011 | 12 | the twelve `DAT\*.BIN` |
| 3013 | 1 | `\XA\V.XA;1` |
| 3200 | 1 | `\XA\T.XA;1` |
| 3300 | 1 | `\XA\E.XA;1` |
| 3400 – 3416 | 17 | `\MOVIE\OP.STR;1` and sixteen numbered `.STR` |
| 3500 | 1 | `\DAT\M.D;1` |

Two things stand out. **`B.D` has resource id 1** while everything else got a
decimal block — the battle archive kept the number it had before there was a
scheme. And **the movie block has seventeen entries but the disc has four**;
thirteen of those names cannot be opened here. [10](10-leftovers.md).

Files are opened by ISO path, not by LBA: the game issues a real directory
lookup for `\DAT\M.D;1` and friends. That is slower than caching extents, and
it is why the disc-swap check in §6 can work at all.

---

## 6. Which disc is in the drive

At `0x8002BAA0` the game formats file names and asks the drive whether they
exist:

```
for (i = 0; i < 3; i++) {
    sprintf(buf, "\\SLPS_030.5%c;1", '0' + i);   if (exists(buf)) break;
    sprintf(buf, "\\SLPS_030.4%c;1", '5' + i);   if (exists(buf)) break;
}
```

with up to six retries around the whole loop, and the resulting `i` — 0, 1 or 2
— stored as the disc number.

So the build recognises **two three-disc sets**: `SLPS_030.50 / .51 / .52`,
which is this one, and **`SLPS_030.45 / .46 / .47`**, which is not. Nothing
else in the binary mentions the second set. It is the same game with a
different catalogue block, and which release that is cannot be settled from
this disc alone. [99](99-open-questions.md).

Immediately afterwards the same routine checks for `\DEBUG.TXT;1` and, if it
finds it, sets bit 1 of a flag word at `0x800D3450`. There is no `DEBUG.TXT` on
this disc. [10](10-leftovers.md).

---

## 7. What the runtime is

Three RCS keyword strings survive in the linked PSY-Q library code:

```
0x8001F210  $Id: sys.c,v 1.140 1998/01/12 07:52:27 noda Exp yos $
0x8001F888  $Id: bios.c,v 1.86 1997/03/28 07:42:42 makoto Exp yos $
0x8001F960  $Id: intr.c,v 1.75 1997/02/07 09:00:36 makoto Exp $
```

The *Tales of Destiny* disc, mastered December 1997, carries the same three
modules, and comparing them is more informative than reading either alone:

| Module | Destiny, 1997 | Eternia, 2000 |
|---|---|---|
| `sys.c` | 1.135, 1997-09-02, `Exp $` | **1.140**, 1998-01-12, `Exp yos $` |
| `bios.c` | 1.86, 1997-03-28, `Exp $` | 1.86, 1997-03-28, `Exp yos $` |
| `intr.c` | **1.76**, 1997-02-12 | **1.75**, 1997-02-07 |

`sys.c` moved forward five revisions. `bios.c` is the same revision checked out
under a different lock (`yos`). And `intr.c` went *backwards*: the October 2000
build links a revision five days older than the December 1997 one.

The library Namco linked against in 2000 was not simply a newer PSY-Q. It was a
particular snapshot, frozen around January 1998, that differs from Destiny's in
both directions. Nothing here is a bug — the two projects just took their
copies at different moments — but it does say that the toolchain was pinned per
project rather than tracked.

The rest of the PSY-Q surface is visible as its command-name and error-name
tables — `CdlReadS`, `CdlSetfilter`, `DiskError`, `MDEC_in_sync`,
`ClearImage`, `LoadImage2` and the rest — and as the GTE opcodes throughout the
code. There is no evidence of any middleware beyond PSY-Q.

---

## 8. The build stamp

```
0x80098FAC  Ver. Oct 29 2000 16:14:40
0x80098FDB  2000 NAMCO LTD., ALL RIGHTS RESERVED
```

A `__DATE__` / `__TIME__` pair, sitting immediately before the copyright line.
The volume descriptor's creation field records `10-29` and `16` with the year
blanked, so the master was cut the same day the executable was compiled — while
every file in the ISO directory is dated four weeks earlier. [02](02-disc.md).

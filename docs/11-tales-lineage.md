# 11 — The Tales lineage

Three games, five years, two consoles, one team. This document is only the
comparison; the format that carries most of the weight is documented on its own
in
[tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc), and
the per-title detail is in
[snes-talesofphantasia-doc](https://github.com/vs-sr-dev/snes-talesofphantasia-doc)
and
[ps1-talesofdestiny-doc](https://github.com/vs-sr-dev/ps1-talesofdestiny-doc).

| | Phantasia, SFC 1995 | Destiny, PS1 1997 | **Eternia, PS1 2000** |
|---|---|---|---|
| Medium | 6 MiB ExHiROM cartridge | 1 disc, 220,544 sectors | **3 discs; disc 1 is 282,333 sectors** |
| Executable | — | 1,155,072 B at `0x800A0000` | **794,624 B at `0x80010000`** |
| Codec | in-house LZSS `$81`/`$83` | in-house LZSS 1/3 | **the same, 1/3** |
| Dictionary | none | 4 KiB ring, 3,840-byte preload | **identical, to the instruction** |
| Stored method | used, 3 blocks | present, **broken**, never used | **fixed, used 969 times** |
| Blocks | 1,089 | 6,638 | **21,054** |
| Ratio | 1.85× | 3.13× | **2.37×** |
| Asset addressing | literal `bank:offset` immediates | 5 extent tables in the executable | **3 in the executable, 1 on the disc** |
| Container | 4 sparse local directories | offsets, two variants | **offsets and (offset, length), both** |
| Images | 4bpp planar tiles | TIM | **TIM** |
| Music | hand-written SPC700 driver | 94 SEQ on the disc, VAB in the executable | **111 SEQ on the disc + 284 in the executable; 32 VAB on the disc** |
| Voice | none | 194 MB XA, 8 ch stereo 37.8 kHz | **217 MB XA, 16 ch mono 37.8 kHz** |
| Video | none | 6 STR, 4,315 frames, 3 bitstream versions | **4 STR, 5,578 frames, one version** |
| Script | in ROM | 538,900 strings in 1,311 map extents | **78,821 strings in 900 map extents (disc 1)** |
| Font | in ROM | per-file glyph inventories, indexing unsolved | **3,426 glyphs in the executable, JIS level 1 complete** |
| Debug switch | — | `DEBUG.TXT` | **`DEBUG.TXT`, and a whole debug room** |

---

## 1. The codec did not change

This is the headline and it is not a resemblance — it is the same object.

Set Eternia's decompressors beside Destiny's and the first **53 words** of the
method-1 routine and the first **50** of method 3 are identical, word for word:
the zero loop, the 256-iteration `(i, 0x00)` loop, the 256-iteration
`(i, 0xFF)` loop, `RING - 18` and `RING - 17`. Those prologues contain no
address constants, so nothing there could differ merely because the code moved.

After the prologue the two builds diverge in register allocation only —
Destiny's method-3 routine holds its flag register in `t5` where Eternia's uses
`t4` — which is what two builds of one source file three years apart look like.

Add the Super Famicom side and the constants line up too: the same nine-byte
header, the same `+3` and `+19` run bases, the same 4 KiB window. The `+19` is
an artefact of the 65816's `MVN` instruction, which neither PlayStation build
has any reason to reproduce, and both reproduce it.

**Five years, two CPU architectures, three games, one packer.**
[04](04-block-codec.md) and the shared specification.

---

## 2. Two things Eternia settles that Destiny left open

Section 8 of the shared specification asked whether a third dialect existed and
named *Tales of Eternia* as the title that would answer it. It does, and the
answer is no — there is no third dialect. But two other questions moved.

**The stored path.** Destiny's method 0 was wired to the wrong source pointer
and would have emitted its own nine header bytes in front of the data; nothing
caught it because no block on that disc used method 0. Eternia's dispatcher
does `addiu a1, s0, 9`. The pointer is right, and 969 blocks use it — all in
`DAT/B.D`, all 16 to 28 bytes, all with `packed == unpacked`. The dead path
came alive and the bug is gone.

**The preload's actual value.** Both PlayStation games build a 3,840-byte
synthetic dictionary; nobody had measured whether the packer reaches it.
Instrumenting every one of Eternia's 20,085 compressed blocks:

| Region | Reads | Share | Distinct addresses used |
|---|---:|---:|---|
| `(i, 0x00)` pairs | 204,808 | 19.7% | 1,297 of 2,048 |
| `(i, 0xFF)` pairs | 76,819 | 7.4% | 704 of 1,792 |
| zeroed tail below the cursor | 757,501 | 72.9% | **36** of 256 |

Every block reads the preload at least once, none reads at or above its own
cursor, and three quarters of the traffic is the plain zeroed tail — a service
an empty cleared ring would provide just as well. The synthetic halves are
genuinely used, over two thousand distinct addresses, but the single most
valuable thing about the dictionary is that it starts *cleared*.

---

## 3. Everything else moved

The codec is the constant. Around it, almost every decision was revisited.

**Where the directory lives.** Destiny compiled all five of its extent tables
into the executable, so deleting `SLPS_011.00` made 131 MB unreadable. Eternia
compiled three of four — and moved `B.D`'s onto the disc as `DAT/B.B`, leaving
the stale compiled copy behind. That is the transition happening, mid-build.
[10](10-leftovers.md) §3.

**Where the memory went.** Destiny's executable occupied `0x800A0000`–
`0x801B9000` and left under 300 KB. Eternia's is 352 KB smaller and loads
576 KB lower; the working set above the overlay slots is nearly 900 KB. Almost
all of that difference went into how much of a map can be resident at once.

**Where the audio lives.** Destiny put its VAB headers in the executable and
its SEQ on the disc. Eternia does the opposite: 32 VABs in `SG/A.D`, and a
58 KB bank of **284 sound-effect sequences compiled into the executable** —
while the music, 111 more sequences, stays on the disc. And the two banks use
different tick resolutions: 48 for the music, matching Destiny's, and 480 for
the effects.

**What the drive is spent on.** Both discs saturate a double-speed CD exactly.
Destiny does it with eight stereo 37.8 kHz XA channels (18.75 sectors/s each);
Eternia with sixteen mono 37.8 kHz channels (9.375 each). Same 150 sectors per
second, opposite trade: Eternia gave up stereo to double the number of voices
that can speak at the same time, which is what a game built around six-person
skits needs.

> *A note on the earlier figure.* The *Tales of Destiny* pipeline used to
> record its XA as "mono 18.9 kHz", from a coding-byte decoder with its three
> two-bit fields in the wrong order. The disc settles it arithmetically:
> Eternia's `OP.STR` carries 2,469 audio sectors for 19,752 total, and at
> stereo 37.8 kHz that is 131.7 seconds, exactly the length of 19,752 sectors
> at 150 per second — while mono 18.9 kHz would be four times too much audio.
> The same test on Destiny's own four event movies gives the same answer to two
> decimal places, so its XA is stereo 37.8 kHz too. That pipeline has since
> been corrected, and the corrected reading makes its "matched to double speed"
> claim exact rather than approximate: 8 × 18.75 = 150.

**How much duplication is acceptable.** Destiny fitted 1,315 maps into 131 MB.
Eternia fits 903 into 178 MB — and 50.6% of that archive is **eight sprite
sheets stored about 870 times each**, 90.5 MB, because a map load should be one
seek and one sequential read. Three discs bought the room to make that trade;
one disc never could. [06](06-graphics.md).

**How the text is drawn.** Destiny's font indexing is still open in its own
pipeline. Eternia solved the problem by not having one: it ships the entire
JIS X 0208 level 1 set, 3,008 kanji plus 418 kana and Latin glyphs, 11×11
pixels at 1bpp, 54,816 bytes inside the executable, indexed by 45 interval
records. [09](09-text.md).

**What the mastering looks like.** Destiny's four ISO directories carry the
real mastering timestamp. Eternia's five carry **1994-06-06**, six months
before the PlayStation launched in Japan, at five different times six minutes
apart — while every file is dated 2000-10-02 and the executable was compiled on
2000-10-29. Three different clocks in one image.

---

## 4. What the series kept

Strip out everything that changed and four things survive from 1995 to 2000:

1. **the block codec**, to the instruction;
2. **the debug switch** — a file called `DEBUG.TXT` in the disc root;
3. **the habit of putting the script inside the map**, uncompressed, rather
   than in a text archive;
4. **Sony's formats for everything Namco did not have to write** — which on the
   Super Famicom meant writing the sound driver by hand, and on the PlayStation
   meant TIM, SEQ, VAB, XA and STR without exception.

The first is the one that matters, and it is documented once, for all three
games, in
[tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc).

---

## 5. What a fourth title would settle

The boundary the shared specification draws is *Wolf Team's own titles, on
platforms where they wrote the decompressor themselves*. Eternia is inside it
and confirms it. What is still untested:

* **The PlayStation 2 remakes** — *Tales of Destiny 2* (2002) and the
  *Destiny* remake (2006). If the codec is there, the boundary widens by
  another console generation. If it is not, the split is 2000/2002 and the
  cause is probably the same one that killed it on the Game Boy Advance: a
  platform with its own decompression services.
* **The PSP port of Eternia** (2005) and the Western PlayStation release
  (*Tales of Eternia*, PAL, 2001). The Western disc is the same build with a
  different script; whether the codec, the debug room and the stale `B.D`
  index survived localisation is a question one disc image would answer.
* **Discs 2 and 3 of this set.** Thirteen of the seventeen movies, the rest of
  the script, and whether `3.DA` is silent there too.

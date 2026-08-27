# 99 — Open questions

Everything observed and not explained, collected here rather than softened
where it appears. Each entry says what is known, what is not, and what would
settle it.

---

## The largest one: the map data schema

Every map's last container slot decodes to a **nine-slot container** whose
members are the map's geometry, its entity table and its event script. The
container is understood; the members are not.

```
slot 0   ~9 KB    64 00 00 00 E9 0E 18 00 …   geometry or collision
slot 1   16 B     30 00 00 00 00 …
slot 2   ~44 B    43 41 01 00 01 04 04 01 …
slot 3   absent in map 0
slot 4   absent in map 0
slot 5   ~5 KB    22 02 00 C0 00 02 10 20 …
slot 6   ~600 B   23 00 00 00 14 0F 10 10 …   entity or event table
slot 7   varies
slot 8   varies
```

Which slot holds the text varies by map — `/3/` in some, `/4/`, `/5/` or `/6/`
in others — so the nine slots are a fixed schema of which only some are
populated, not a list. That is as far as this repository goes.

**To attack it:** the strings are recovered and their offsets are known, so the
event script's opcodes can be found by looking at what precedes each string
pointer. Cross-referencing three or four maps whose content is known from
playing the game would separate geometry from script quickly.

---

## The 36-byte manifest at the head of every map

`/0/0/` of every map is 36 uncompressed bytes of `u16`:

```
0001 0002 0003 0004 0005 0006 0007 0013
02DA 019E 010D 028C 0209
0008 0009 000A 000B 0000
```

Three runs: small ascending ids, five larger values, more small ascending ids,
a terminator. Given that it sits immediately in front of the eight shared
sprite sheets, the most likely reading is a manifest — which sibling member is
which resource, or where each goes in video memory — but nothing here confirms
it. The five larger values (0x02DA, 0x019E, 0x010D, 0x028C, 0x0209) are in the
range of map or event ids.

---

## Bit 7 of the font's advance byte

526 of the 3,426 glyphs have bit 7 set in their advance byte. It is not part of
the width — the low seven bits give a clean 2-to-11-pixel distribution — and it
is **not** the 121st pixel that fifteen bytes cannot hold: `す` and `ず` differ
in exactly three bits, both in rows 0 and 1, and `ず` is flagged while `す` is
not.

Flagged glyphs are more likely to have ink in the bottom-right of the cell
(68.7% against 45.6% for unflagged), which is consistent with a "this glyph
fills its cell, do not overlap the next one" hint, but the text renderer has
not been traced far enough to say.

**To attack it:** find the code that reads `buf[glyph] & 0x80` — the lookup at
`0x800286xx` returns the record pointer, so whatever consumes it is one call
site away.

---

## What `SLPS-03045/46/47` is

The disc-identification routine at `0x8002BAA0` accepts two three-disc sets:
`SLPS_030.50/51/52`, which is this one, and `SLPS_030.45/46/47`, which is not.
The two are interchangeable — the same disc number comes out of the loop either
way — and nothing else in the executable mentions the second family.

The obvious candidates are a second retail pressing, a boxed edition, or a
budget reissue, but disc 1 of one set cannot distinguish them. **To attack it:**
the catalogue number of any other *Tales of Eternia* PlayStation pressing.

---

## Why there is a silent CD-DA track

`3.DA` is 3:02.11 of digital silence, referenced by nothing in the executable,
and stamped four months earlier than every other file on the disc. It is a real
track: the `.cue` declares it, the volume descriptor counts its blocks, and the
ISO directory gives it the CD-DA attribute bit.

Two readings both fit disc 1: it reserves the audio area for music that ended
up as SEQ, or it is what the mastering template always emits. **To attack it:**
discs 2 and 3. If they carry silent tracks of the same length it is a template;
if one of them carries actual audio it was reserved space that got used.

---

## The `GPS\0` header

`FIELD/ORVS.BIN` and `FIELD/RACE.BIN` — and only those two of the thirty-three
overlays — begin with the four bytes `47 50 53 00`, followed by `2C 00`, then a
16-bit value that differs between them, then a 4-byte-aligned Shift-JIS string
pool, then MIPS code.

No other file on the disc has that header and no code has been found that
checks for it. It may be a tool signature, an unused format marker, or simply
the first string of the pool. **To attack it:** the loader that reads
`FIELD/*.BIN` into the overlay slot at `0x8011E390`.

---

## VAB "version 32"

Twenty-nine of the thirty-two sample banks in `SG/A.D` declare version 32 in
the field where the other three, and every bank on the *Tales of Destiny*
disc, declare 7. They are otherwise well-formed: the program table is at
`+0x20` where it should be, each declares 4 programs / 4 tones / 4 waveforms,
and the twenty-nine `fsize` values sum to exactly the archive member's length.

**To attack it:** decode one of them to SPU-ADPCM and see whether the standard
v7 header layout actually locates the waveforms, or whether something at
`+0x20` differs.

---

## One SEQ that does not parse

110 of the 111 sequences in `SG/A.D` member 35 walk cleanly to an `FF 2F 00`
end-of-track marker. The one at member offset `0x401ADA` — resolution 48,
tempo 1,000,000 µs — runs off the end of the event grammar this repository's
parser implements. It may use a meta-event the parser does not handle, or it
may be genuinely malformed.

---

## Palettes addressed outside video memory

Six CLUT rectangles in the corpus run past row 511: `(0, 498)` 16×16,
`(0, 499)` 16×16, `(0, 500)` 16×14 and 16×16, `(0, 501)` 16×16, and
`(0, 504)` 16×16 with 61 copies — 75 palette uploads in all naming rows 512 to
519.

Since VRAM has 512 rows, the loader cannot be doing a literal `LoadImage` at
the stated rectangle for those images: it relocates, clamps or ignores the
coordinates. Every other rectangle on the disc fits, and the coordinates remain
the best available evidence for the VRAM layout, but they are a request rather
than a record. **To attack it:** the TIM loader.

---

## What the five one-byte overruns mean

Five method-3 blocks, all 256×256 8bpp TIMs, all in maps 1 and 8 through 11 of
`DAT/M.D`, produce 66,081 bytes where their header declares 66,080. The extra
byte is one more `0xFF` past a structure whose own internal lengths tile 66,080
exactly, and the console's decoder — input-driven, not output-driven — writes
it too.

It is a packer bug and it is harmless in practice, but *why* the packer chose a
run one longer than the tail needed is not explained. The five streams end with
the same run-escape token, so whatever it is, it is deterministic.

---

## Whether the debug room is reachable

Map 0 of `DAT/M.D` is a complete developer menu system ([10](10-leftovers.md)).
Nothing about the archive prevents it from being loaded — it is member 0 of an
ordinary index — but no code path has been traced that asks for it. Bit 1 of
the flag word at `0x800D3450`, set when `DEBUG.TXT` exists in the disc root, is
the obvious candidate.

**To attack it:** thirty-five instructions read `13392(reg)`; one of them
decides.

---

## What `SG` and `A.D` stand for

`FIELD` and `MOVIE` and `XA` and `DAT` explain themselves. `SG` holds the eight
mini-game overlays — sushi, dance, rafting, sea war, two trains, `CRB`, `WIS` —
which suggests *sub-game*, but it also holds `A.D`, which is the sound banks,
the menu artwork and the music. Either `A.D` is misfiled or `SG` means
something else.

`CRB` and `WIS` are likewise unidentified; neither carries a Shift-JIS string
pool that names it.

---

## Everything below the surface of `FIELD/F.D`

Nineteen of `F.D`'s thirty members are raw, sector-aligned, and up to 6 MiB
each; three of them are exactly 6,291,456 bytes with about 78% of the content
zero, so roughly 9.7 MB of the file is reserved space inside fixed-size slots.
Members 6 through 9 share a byte pattern at `+0x100`, so they are four
instances of one structure.

Nothing here decodes the world-map terrain format. It is the largest
uncompressed structure on the disc and the only major one this repository does
not open at all.

---

## Discs 2 and 3

Everything in this repository is measured from disc 1. The parts of the game
that provably continue elsewhere:

* thirteen of the seventeen movies in the resource table;
* the rest of the script — 78,821 strings here against *Tales of Destiny*'s
  538,900 on one disc;
* the rest of the voice, if the pattern of three files per disc holds;
* whether the `B.D` index is stale on those discs too, and whether the debug
  room is on all three.

# 06 — Graphics

Every image on this disc is a **TIM**, Sony's own format, with its video-memory
coordinates written into it. There is no other image format anywhere: no
tile-and-map scheme, no palette container, nothing in-house. Namco wrote the
compressor and used Sony's everything else.

15,506 of the 21,054 decoded blocks — 73.6% — are TIMs.

Tool: [`toe_vram.py`](../tools/toe_vram.py).
Reports: [`vram-map.txt`](../reports/vram-map.txt),
[`vram-rects.csv`](../reports/vram-rects.csv),
[`dupes.txt`](../reports/dupes.txt).

---

## 1. TIM, and only TIM

```
+0   u32   0x00000010     the TIM tag
+4   u32   flags          bits 0-1 = 0 4bpp / 1 8bpp / 2 16bpp;  bit 3 = CLUT present
+8         CLUT block     u32 length, u16 x, u16 y, u16 w, u16 h, then w*h halfwords
+..        image block    u32 length, u16 x, u16 y, u16 w, u16 h, then w*h halfwords
```

`w` is measured in 16-bit words, so a 4bpp image is four pixels per word and an
8bpp image two. Both blocks declare their own length, and on this disc those
lengths tile the decoded buffer exactly — which is what makes the negative
control in [04](04-block-codec.md) work.

Only 4bpp and 8bpp occur. No 16bpp texture and no 24bpp image is used for
anything but the movies, which do not go through TIM at all.

---

## 2. The video memory map

230 distinct image rectangles and 108 distinct palette rectangles, measured
from the assets rather than from the running game:

```
        0                320        512        640        768       1024
      0 ┌────────────────┬──────────┬──────────┬──────────┬──────────┐
        │  frame buffers │  8bpp texture pages, 256x256                │
        │  320x240 x2    │  and 4bpp sprite sheets, 240-256 wide       │
    256 ├────────────────┼─────────────────────────────────────────────┤
        │                │  more of the same, second band              │
    384 ├────────────────┼─────────────────────────────────────────────┤
        │                │                                             │
    480 ├──────────────────────────────────────────────────────────────┤
        │  palettes:  (0,480) (256,480) (256,496) and 24 other rows     │
    512 └──────────────────────────────────────────────────────────────┘
```

Image data appears at only twelve distinct `y` values — 0, 64, 88, 96, 176,
200, 222, 256, 312, 376, 384 and 480 — and palettes at twenty-eight rows
between 480 and 511 plus a handful up in the texture area.

The busiest rectangles, by how many separate images claim them:

| Format | Rectangle | Pixels | Images |
|---|---|---|---:|
| 4bpp | (320, 0) 64×256 words | 256×256 | 1,577 |
| 4bpp | (512, 0) 60×96 words | 240×96 | 1,107 |
| 8bpp | (320, 0) 128×256 words | 256×256 | 898 |
| 4bpp | (512, 256) 62×240 words | 248×240 | 886 |
| 4bpp | (512, 0) 60×48 words | 240×48 | 226 |

The four 256-colour palette slots at `(0, 480)`, `(0, 482)`, `(0, 484)` and
`(256, 496)` and the sixteen-colour bank at `(256, 480)` account for most of
the CLUT uploads.

### The rectangles that do not exist

Six CLUT rectangles run **past the bottom of video memory**: `(0, 498)` 16×16,
`(0, 499)` 16×16, `(0, 500)` 16×14 and 16×16, `(0, 501)` 16×16, and `(0, 504)`
16×16 with 61 copies. A 16-row palette block at `y = 504` occupies rows 504 to
519, and VRAM has 512 rows. Seventy-five palette uploads name a rectangle that
is not addressable.

So whatever the loader does with a TIM's coordinates, for those images it is
not a literal `LoadImage` at the stated rectangle — it must relocate, clamp or
ignore them. The coordinates are still the best evidence available for how
video memory is laid out, and every other rectangle on the disc fits, but the
seventy-five are a reminder that they are a *request*, not a record.

Nine rectangles, 70 image copies, also sit at `x < 320`, inside the area a
320×240 double buffer would occupy. Same caveat.

---

## 3. Ninety megabytes of the same eight pictures

This is the single largest fact about the disc.

`tools/dupes.py` hashes every block's packed stream and counts repeats. In
`DAT/M.D`:

```
14,200 blocks, 4,048 distinct (28.5%)
178,729,627 bytes of packed block, 72,074,872 of it distinct
106,654,755 bytes (59.7%) are a block that also occurs elsewhere
```

**Just under 60% of a 178 MB archive is bytes that are already somewhere else
in the same archive.** And the repetition is concentrated in eight blocks:

| Copies | Block, header included | Unpacked | Total on disc | Image |
|---:|---:|---:|---:|---|
| 886 | 13,754 | 29,920 | 12,186,044 | 4bpp 248×240 → VRAM (640, 0) |
| 877 | 13,689 | 29,920 | 12,005,253 | 4bpp 248×240 → VRAM (640, 0) |
| 875 | 14,499 | 29,920 | 12,686,625 | 4bpp 248×240 → VRAM (640, 0) |
| 873 | 13,191 | 29,920 | 11,515,743 | 4bpp 248×240 → VRAM (640, 0) |
| 868 | 15,446 | 29,920 | 13,407,128 | 4bpp 248×240 → VRAM (512, 256) |
| 868 | 13,637 | 29,920 | 11,836,916 | 4bpp 248×240 → VRAM (640, 0) |
| 867 | 15,570 | 29,920 | 13,499,190 | 4bpp 248×240 → VRAM (640, 0) |
| 887 | 3,802 | 11,616 | 3,372,374 | 4bpp 240×96 → VRAM (512, 0) |

**90,509,273 bytes — 50.6% of `DAT/M.D`, and about a seventh of everything on
the disc — is these eight images.** Rendered, they are the party's field sprite sheets: five or six
columns of a walking figure per sheet, plus one smaller sheet.

They occupy slots `/0/1/` through `/0/8/` of every map's first sub-container,
in the same order, with the same packed bytes. About 870 of the 903 maps carry
all eight; the rest carry a subset.

`DAT/B.D` is the same story at a smaller scale: 6,757 blocks, 2,309 distinct,
**65.1% of the archive** is duplicated — but there the repeats are spread over
hundreds of different blocks rather than concentrated in eight, so they look
like shared enemy and effect sheets rather than one resident cast.

`FIELD/F.D` has **no** duplicate blocks at all, and `SG/A.D` has 2.9%.

### Why

Nothing in the format forbids sharing. The index is a flat array of offsets;
two maps could point at the same extent, or a map could reference a block in
another map's extent, and the walker would never know the difference. It does
not happen once in 903 maps.

The reason is visible in the layout. `DAT/M.D` is 87,329 contiguous sectors and
a map is a contiguous run inside it. Loading a map is **one seek and one
sequential read**, and everything the map needs — party sprites included — is
inside that run. A shared resident pool would mean either keeping the sprites
in RAM across a load (Eternia's working set is already close to 900 KB, see
[03](03-executable.md)) or a second seek to fetch them.

On a double-speed drive a seek costs a fraction of a second and disc space
costs nothing once you have already decided to ship three discs. Eternia spent
90 MB to save a seek per map load, and it is one of the clearest examples on
the PlayStation of that trade being made deliberately.

*Tales of Destiny*, with 1,315 maps in 131 MB, could not have afforded it.

---

## 4. What the images are

| Where | Format | Typical size | What |
|---|---|---|---|
| `M.D` `/0/1/`–`/0/8/` | 4bpp | 248×240 | the party's field sprite sheets, in every map |
| `M.D` `/0/9/`+ | 4bpp | 240×48 to 248×240 | the map's own NPCs and props |
| `M.D` `/1/`–`/n/` | 8bpp | 256×256 | the map's background texture pages |
| `B.D` | 4bpp, 8bpp | 240×96 to 256×256 | battle backgrounds, enemies, effects |
| `A.D` | 4bpp, 8bpp | 32×32 to 256×256 | menu and status-screen art, uncompressed |
| `F.D` | 4bpp | 32×32 to 256×256 | eleven compressed sheets; the world map itself is raw |

### `FIELD/F.D` is barely compressed at all

Of its 30 members, **eleven** are codec blocks and all eleven decode to TIMs.
The other nineteen are raw: 1.5 to 6 MiB each, sector-aligned, read straight
into memory. Three of them are exactly 6,291,456 bytes — 6 MiB — and about 78%
of each is zero, so roughly 9.7 MB of `F.D` is reserved space inside
fixed-size slots that the content does not fill. 56.6% of the whole file is
zero bytes.

That is the opposite discipline from `M.D`, and it fits: the world map is one
enormous streamed structure with a fixed slot layout, read in pieces at fixed
offsets while the player flies over it, and a compressed slot could not be
addressed at a sector boundary.

### `SG/A.D` does not compress its images either

`SG/A.D` is the only archive that stores TIMs **uncompressed** — its members 1
to 34 are bare TIM files with no block header at all, sitting directly in the
container. Everything else on the disc is packed.

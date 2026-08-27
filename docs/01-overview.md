# 01 — Overview

*Tales of Eternia*, the Japanese PlayStation release, ships on three discs.
This repository documents **disc 1**, the only one I have. Everything below is
measured from that disc; where a claim would need the other two, it says so.

---

## The image

| | |
|---|---|
| Catalogue number on the disc | `SLPS_030.50` — SLPS-03050 |
| Tracks | one MODE2/2352 data track, one CD-DA track |
| Data track | 664,047,216 bytes, **282,333 sectors** |
| Audio track | 32,123,616 bytes, 13,658 sectors, **3:02.08** |
| Volume identifier | `TALESOFETERNIA` |
| Publisher / preparer | `NAMCO LIMITED` |
| Executable build stamp | **`Ver. Oct 29 2000 16:14:40`** |
| Copyright string | `2000 NAMCO LTD., ALL RIGHTS RESERVED` |

```
Tales of Eternia (Japan) (Disc 1) (Track 1).bin
  664,047,216   md5 71a30d58b8318aebcc70b6aac04f4f53
                sha1 01f11aa1349ec408f040318862908499fbf4e30c

Tales of Eternia (Japan) (Disc 1) (Track 2).bin
   32,123,616   md5 f11b920d249bcbd76627f50135bea466
                sha1 773a46c3e786999c4ede2b728b480f8c5e7765c6

SLPS_030.50 (extracted from the file system)
      794,624   md5 b918000f86a7a3604602a06c2c6ada92
                sha1 0e461086b49d4bed0a8648d7ab4b841abfae9336
```

The `.cue` declares `TRACK 01 MODE2/2352` and `TRACK 02 AUDIO` with a two-second
index-0 pregap. Nothing else.

---

## The shape of the disc

Forty-eight files in five directories, and six of them are 99.6% of the disc.
Measured in sectors, because a third of the track is Form 2 and byte counts
from the ISO directory understate it:

| Region | Sectors | % of the 282,333-sector track |
|---|---:|---:|
| `XA/*.XA` — voice | 106,080 | 37.6% |
| `DAT/M.D` — 903 maps | 87,329 | 30.9% |
| `MOVIE/*.STR` — video | 55,824 | 19.8% |
| `FIELD/F.D` — the world map | 13,470 | 4.8% |
| `DAT/B.D` — 1,289 battle sets | 12,078 | 4.3% |
| `SG/A.D` — sound banks and UI art | 6,151 | 2.2% |
| 33 `.BIN` code overlays (1,671,044 bytes) | 831 | 0.3% |
| `SLPS_030.50` + `SYSTEM.CNF` | 389 | 0.1% |
| directory records, inter-file gaps, lead-out | 181 | 0.1% |

Four numbers give the character of the build:

* **The executable is 794,624 bytes and loads at `0x80010000`.** *Tales of
  Destiny*, three years earlier, loaded 1,155,072 bytes at `0x800A0000`.
  Eternia's is smaller and sits lower, which leaves the top of the 2 MB of RAM
  free for a much larger streaming working set. See
  [03](03-executable.md).

* **Nothing on the disc is a format Namco wrote, except the compressor.** TIM
  for images, SEQ and VAB for music, XA for voice, STR/MDEC for video, PSY-Q
  for the runtime. The only in-house format is the block codec — and that one
  is the *same* codec, byte-identical in places, that shipped on the Super
  Famicom in 1995. See [04](04-block-codec.md) and
  [11](11-tales-lineage.md).

* **21,054 packed blocks decode, 204.7 MB → 485.9 MB.** Five of them produce
  one byte more than they declare, and those five are enumerated. Everything
  else is exact. See [04](04-block-codec.md).

* **About 90 MB of the disc is eight pictures, stored 870 times each.** Every
  map in `DAT/M.D` carries its own private copy of the party's field sprite
  sheets, because a map load is one contiguous read and there is no shared
  resident asset pool. See [06](06-graphics.md).

---

## What is not here

The disc has no debug symbols, no map file, no source paths in the executable,
and no `DEBUG.TXT`. It does have, in order of how much they say:

* a **complete developer debug room** in map 0 of `DAT/M.D`, in Japanese,
  including a message one developer left for their colleagues;
* the **source directory tree of the voice authoring**, recovered from
  63 MB of uncleared filler sectors inside the XA files;
* a **stale copy of the `B.D` directory** still compiled into the executable,
  no longer matching the archive it describes;
* names for **thirteen movies that are not on this disc** and nine numbers
  that were never used at all.

All of it is in [10](10-leftovers.md).

---

## How to reproduce anything here

Every figure in these documents comes from a tool in [`tools/`](../tools/), run
against a disc image you supply. The outputs are committed under
[`reports/`](../reports/). The tools bundle no game data and the repository
contains none.

```sh
export TOE="/path/to/Tales of Eternia (Japan) (Disc 1) (Track 1).bin"
python tools/iso9660.py "$TOE" --extract iso/
python tools/verify.py   iso/SLPS_030.50 iso
```

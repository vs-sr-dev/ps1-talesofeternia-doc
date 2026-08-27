# Tales of Eternia (PlayStation, Japan) — structural documentation

Reverse-engineering notes on **SLPS-03050**, disc 1 of the Japanese
PlayStation release of Namco / Wolf Team's *Tales of Eternia*, built
29 October 2000.

This repository is **documentation and analysis only**. It contains no disc
image, no extracted asset, no patch and no translation. The tools operate on an
image you supply yourself; every number quoted in the documents was produced by
running them, and their output is committed under [`reports/`](reports/) so the
claims can be checked without owning the disc.

There is **no porting, BYOA or modding intent**. The goal is a written record
of how this build is put together — and of what five years of *Tales* did and
did not change.

---

## TL;DR — what this disc actually is

| | |
|---|---|
| Disc | one MODE2/2352 data track of 282,333 sectors + a 3-minute CD-DA track |
| File system | plain ISO 9660 with the Sony CD-XA extension — **48 files**, five directories |
| Executable | `SLPS_030.50`, 794,624 bytes, loaded at **`0x80010000`**, `main` at `0x80022CD4` |
| Build stamp | **`Ver. Oct 29 2000 16:14:40`**, next to Mutsumi Inomata's name |
| Codec | the **same** in-house LZSS as 1995 and 1997 — 212 bytes of identical machine code |
| Blocks | **21,054** packed blocks, 204.7 MB → 485.9 MB (2.37×), five one-byte overruns |
| Containers | two layouts, offsets and (offset, length), both in the same build |
| Directories | three compiled into the executable, one moved onto the disc — **and the old copy left behind** |
| Maps | **903** in a 178 MB archive, of which **50.6% is eight pictures stored 870 times each** |
| Graphics | stock Sony **TIM**, 15,506 of them, 230 distinct VRAM rectangles |
| Music | 111 SEQ on the disc, **284 more compiled into the executable**, 32 VAB banks |
| Voice | 217 MB of XA, mono 37.8 kHz, on a **sixteen-channel** interleave — exactly the 2× drive budget |
| Video | four `.STR`, 5,578 frames, 304×160 and 304×224, one encoder setting |
| Font | **3,426 glyphs in the executable** — the complete JIS level 1 set, 11×11 at 1bpp |
| Script | 78,821 Shift-JIS strings inside the maps, on disc 1 alone |
| Slack | 178 of 282,333 sectors outside any file — 0.063% |
| Leftovers | a **developer debug room**, 63 MB of dirty mastering buffers, and a stale directory |

Four structural facts carry most of the weight.

**The compressor is the same object, not a descendant.** Line Eternia's two
decompressors up against *Tales of Destiny*'s and the first 53 and 50 words are
identical, word for word — the whole of the ring-preload prologue, which
contains no address constants for a relocation to change. Five years, three
games, two CPU architectures, one packer. See
[04](docs/04-block-codec.md), [11](docs/11-tales-lineage.md), and
[tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc) for
the format on its own.

**About 90 MB of the disc is eight pictures.** Every one of the 903 maps in
`DAT/M.D` carries its own copy of the party's field sprite sheets, because a
map load is one seek and one sequential read and there is no shared resident
pool. 50.6% of a 178 MB archive is bytes that are already elsewhere in the same
archive. Three discs bought the room to make that trade. See
[06](docs/06-graphics.md).

**The transition from compiled-in directories to on-disc ones is caught
half-finished.** *Destiny* compiled all five of its extent tables into the
executable. Eternia compiled three of four, moved `B.D`'s onto the disc as
`DAT/B.B` — and left the superseded array in the binary, where it still is,
5,160 bytes of directory that no longer describes anything. See
[10](docs/10-leftovers.md).

**Map 0 is a developer debug room, in Japanese, on the retail disc.** Party
editor, craymel grant, "get every item", a 2,048-entry flag switcher — and, in
the middle of it, a message from whoever maintained it to whoever kept asking
them for more: *"Give me a break already. Could you please stop pushing the
things you want to do onto other people and do them yourselves?"* See
[10](docs/10-leftovers.md).

Start at [docs/01-overview.md](docs/01-overview.md).

---

## Documents

| Document | Contents |
|---|---|
| [01 — Overview](docs/01-overview.md) | The tracks, hashes, where the 633 MB goes |
| [02 — The disc](docs/02-disc.md) | ISO 9660, the layout, sector modes, the silent CD-DA track |
| [03 — The executable](docs/03-executable.md) | PS-EXE, the memory map, two overlay slots, the resource table, PSY-Q |
| [04 — The block codec](docs/04-block-codec.md) | Addresses, the corpus, the stored path, what the preload is worth |
| [05 — Containers and the index](docs/05-containers-and-index.md) | Four indices, two container layouts, absent members |
| [06 — Graphics](docs/06-graphics.md) | TIM everywhere, a measured VRAM map, and the 90 MB of duplication |
| [07 — Audio](docs/07-audio.md) | 395 sequences, 32 banks, and a sixteen-channel interleave that fits exactly |
| [08 — Movies](docs/08-movies.md) | Four STR, one encoder, thirteen that are not here |
| [09 — Text and the font](docs/09-text.md) | The script inside the maps; the whole JIS level 1 font, decoded |
| [10 — Leftovers](docs/10-leftovers.md) | The debug room, the build machine's directory tree, the stale index |
| [11 — The Tales lineage](docs/11-tales-lineage.md) | 1995 → 1997 → 2000, measured |
| [99 — Open questions](docs/99-open-questions.md) | What is still unknown, and how to attack it |

## Tools

Dependency-free Python 3 under [`tools/`](tools/). Nothing bundles game data.

```sh
export TOE="/path/to/Tales of Eternia (Japan) (Disc 1) (Track 1).bin"

# the disc
python tools/iso9660.py    "$TOE" --pvd
python tools/iso9660.py    "$TOE"                    # the 48 files, with XA attributes
python tools/iso9660.py    "$TOE" --extract iso/
python tools/sector_map.py "$TOE" --files --runs --channels

# the executable
python tools/dismips.py    iso/SLPS_030.50 --header
python tools/dismips.py    iso/SLPS_030.50 0x80023504 60    # the method-1 decoder
python tools/dismips.py    iso/SLPS_030.50 --strings
python tools/toe_index.py  iso/SLPS_030.50 --check iso/     # the four indices
python tools/toe_index.py  iso/SLPS_030.50 --table M.D
python tools/exe_tables.py iso/SLPS_030.50 --base 0x80010000

# the codec and the containers
python tools/tales_block.py --selftest
python tools/tales_block.py iso/FIELD/F.D 0 -o fd0.bin
python tools/toe_arc.py     iso/DAT/M.D --len 0x3E0D0 --recurse
python tools/verify.py      iso/SLPS_030.50 iso            # decode everything
python tools/verify.py      iso/SLPS_030.50 iso --control  # the negative control
python tools/preload_use.py iso/SLPS_030.50 iso            # what the dictionary is worth
python tools/dupes.py       iso/SLPS_030.50 iso            # what is stored twice

# assets
python tools/toe_vram.py    iso/SLPS_030.50 iso --rects vram.csv
python tools/toe_audio.py   iso/SLPS_030.50 --at 0x8000F800   # 284 SEQ in the executable
python tools/toe_audio.py   iso/SG/A.D                        # 111 SEQ, 32 VAB
python tools/str_probe.py   "$TOE" --str 149536 19752         # OP.STR
python tools/str_probe.py   "$TOE" --xa  175714 30944         # E.XA
python tools/tim.py         fd0.bin

# text
python tools/toe_text.py    iso/SLPS_030.50 iso               # the script census
python tools/toe_text.py    iso/SLPS_030.50 iso --map 0       # the debug room
python tools/toe_text.py    iso/DAT/N.BIN --raw
python tools/toe_font.py    iso/SLPS_030.50 --census
python tools/toe_font.py    iso/SLPS_030.50 --glyph 0x889F

# archaeology
python tools/leftovers.py   "$TOE"
```

## Confidence

Claims in these documents are labelled:

* **Verified** — a reimplementation reproduces the format over the whole
  relevant corpus, and the disagreements are enumerated.
* **Consistent** — the model explains every sample checked, but has not been
  exhaustively proven.
* **Open** — observed but not explained. Everything of this kind is collected
  in [99](docs/99-open-questions.md) rather than softened in place.

| Subject | Status | Coverage |
|---|---|---|
| ISO 9660 volume, file table, XA attributes | Verified | all 48 entries parsed and re-read |
| Sector modes and submodes | Verified | all 282,333 sectors of the data track |
| Free-space census | Verified | 178 sectors, every run identified |
| PS-EXE header, crt0, memory map | Verified | header fields and the entry chain disassembled |
| Block codec, methods 1 and 3 | Verified | 21,054 / 21,054 blocks, five one-byte overruns enumerated |
| Method 0 (stored) | Verified | 969 blocks, `packed == unpacked` in every one |
| Codec identity with *Tales of Destiny* | Verified | 53 and 50 words compared instruction by instruction |
| Preload dictionary usage | Verified | every read in 20,085 blocks traced by ring address |
| Container, both layouts | Verified | 3,100 containers walked across four archives |
| The four indices | Verified | each ends exactly on its archive's size |
| The stale `B.D` copy | Verified | 1,289 of 1,290 entries differ; both readings tested against the archive |
| TIM as the only image format | Verified | 15,506 images, 230 distinct VRAM rectangles |
| Duplicate-block census | Verified | every block hashed; eight blocks account for 90.5 MB |
| SEQ inventory | Verified | 284 / 284 in the executable, 110 / 111 in `SG/A.D` |
| VAB ↔ body pairing | Verified | 3 / 3 split banks; `fsize − header` equals the body exactly |
| VAB "version 32" | **Open** | 29 banks parse, the version field is unexplained |
| STR frame structure | Verified | 5,578 frames, none incomplete, one bitstream version |
| XA coding parameters | Verified | read from every Form-2 subheader; field order fixed against the sector budget |
| The font: geometry, indexing, coverage | Verified | 3,426 glyphs rendered; both interval tables walked |
| Bit 7 of the advance byte | **Open** | 526 glyphs; not width, not the missing pixel |
| The script's location and encoding | Consistent | 903 maps walked, 78,821 strings recovered by heuristic |
| Overlay load addresses | Consistent | slot B pinned for 21 of 23 files; slot A for 2 |
| The map data schema | **Open** | nine slots, container understood, members not |
| `FIELD/F.D`'s world-map format | **Open** | 19 raw members, not opened |
| Whether the debug room is reachable | **Open** | the room is complete; no code path traced to it |

## Licence

Documentation: [CC BY 4.0](LICENSE-DOCS). Tools: [MIT](LICENSE).

*Tales of Eternia* is a trademark of BANDAI NAMCO Entertainment. This project is
unaffiliated with and unendorsed by Bandai Namco, Wolf Team or Sony Interactive
Entertainment.

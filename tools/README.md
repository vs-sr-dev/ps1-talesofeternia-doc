# Tools

Dependency-free Python 3. Nothing here bundles game data; every tool takes a
path to an image or an extracted file you supply.

Run them from the repository root. The examples assume you have extracted the
file system once:

```sh
export TOE="/path/to/Tales of Eternia (Japan) (Disc 1) (Track 1).bin"
python tools/iso9660.py "$TOE" --extract iso/
```

| File | What it does |
|---|---|
| `psxdisc.py` | raw MODE2/2352 sector access; the base every disc-level tool imports |
| `iso9660.py` | volume descriptors, the directory tree, extraction, XA attributes |
| `sector_map.py` | per-file and whole-track sector-mode census, Form 1/2 runs, XA channels |
| `dismips.py` | R3000A / GTE disassembler, string dump, `--find-jal` |
| `tales_block.py` | the shared block-codec reference decoder, both dialects — a verbatim copy from [tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc) |
| `toe_index.py` | the four archive indices, and the stale copy of `B.D`'s |
| `exe_tables.py` | every ascending-u32 run in the executable — the sieve the indices were found with |
| `toe_arc.py` | the container walker: both layouts, absent members, nesting |
| `verify.py` | decode every block in every archive; `--control` runs the wrong-dictionary experiment |
| `preload_use.py` | which bytes of the synthetic dictionary the packer actually reaches |
| `dupes.py` | how much of an archive is a block that occurs elsewhere |
| `toe_vram.py` | every TIM's video-memory rectangle, across the whole corpus |
| `tim.py` | parse one TIM |
| `toe_audio.py` | SEQ and VAB inventory, with end-of-track walking |
| `str_probe.py` | MDEC frame structure in `.STR`; XA coding parameters |
| `vag_probe.py` | SPU-ADPCM plausibility check on a byte range |
| `toe_text.py` | the Shift-JIS script census, per map or over a raw file |
| `toe_font.py` | the font: interval tables, glyph rendering, coverage census |
| `sjis_strings.py` | a blunter Shift-JIS string dump, for files the others do not model |
| `leftovers.py` | the XA filler sectors and the paths recovered from them |

## Two notes on inherited code

`psxdisc.py`, `iso9660.py`, `dismips.py`, `tim.py`, `sector_map.py`,
`str_probe.py`, `vag_probe.py` and `sjis_strings.py` began as copies from the
[ps1-talesofdestiny-doc](https://github.com/vs-sr-dev/ps1-talesofdestiny-doc)
pipeline. Two of them needed correcting, and both corrections change published
numbers:

* **`iso9660.py`** — the CD-XA attribute bits were labelled one position low,
  so Form-1 files read as `MODE2`, interleaved files as `FORM2` and the CD-DA
  track as `INTERLEAVED`. ECMA-168 puts Mode 2 Form 1 at bit 11, Form 2 at 12,
  interleaved at 13, CD-DA at 14 and directory at 15. Fixed here.

* **`str_probe.py`** — the CD-XA coding byte's three two-bit fields were
  decoded in the reverse order, so a coding byte of `0x01` read as
  "mono 18.9 kHz" instead of "stereo 37.8 kHz". The disc settles it
  arithmetically: `OP.STR` has 2,469 audio sectors in 19,752, and stereo
  37.8 kHz makes that 131.7 seconds, exactly 19,752 sectors at the
  double-speed rate — while mono 18.9 kHz would be four times too much audio
  for the movie's length. Fixed here, with the reasoning in the docstring.
  This also means *Tales of Destiny*'s XA, whose coding byte is the same
  `0x01`, is stereo 37.8 kHz rather than mono 18.9 kHz; that pipeline has been
  corrected too.

`tales_block.py` is a verbatim copy of the shared reference decoder and should
stay that way; changes belong upstream.

## Runtimes

On an ordinary desktop, against disc 1:

| Command | Time |
|---|---|
| `iso9660.py --extract` | ~5 s |
| `sector_map.py --files` | ~30 s |
| `verify.py` (whole corpus) | ~100 s |
| `verify.py --control` | ~140 s |
| `preload_use.py` | ~4 min |
| `dupes.py` | ~90 s |
| `toe_vram.py` | ~3 min |
| `toe_text.py` (census) | ~3 min |
| `leftovers.py --filler` | ~4 min |

Everything is pure Python and single-threaded; the block decoder runs at about
5 MB/s of output, which is what dominates.

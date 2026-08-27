# 07 — Audio

Three separate systems, none of them written by Namco:

* **SEQ** for music and jingles — Sony's sequence format, `pQES`;
* **VAB** for the samples those sequences play — Sony's bank format, `pBAV`;
* **XA ADPCM** for voice — the drive's own audio, 217 MB of it.

What is interesting is where each one lives, and what the interleave costs.

Tool: [`toe_audio.py`](../tools/toe_audio.py).
Reports: [`audio-seq-exe.txt`](../reports/audio-seq-exe.txt),
[`audio-ad.txt`](../reports/audio-ad.txt),
[`xa-survey.txt`](../reports/xa-survey.txt).

---

## 1. 284 sequences inside the executable

At `0x800AACA4` the executable stops being code and becomes a solid run of SEQ
files. There are **284 of them**, they occupy `0x800AACA4` to `0x800B949E` —
59,386 bytes — and **all 284 parse to a proper `FF 2F 00` end-of-track
marker**, 58,813 bytes of event stream in total.

```
+0   4     'pQES'
+4   u32   version, 1 throughout
+8   u16   resolution, ticks per quarter note
+10  u24   tempo, microseconds per quarter
+13  u16   metre
+15        events, standard MIDI running status, ending FF 2F 00
```

They are tiny — 22 bytes at the smallest, a median of 92, 2,791 at the largest
— so these are not music. They are the **sound effects, jingles and UI stings**, written as
sequences over the sample banks rather than as samples of their own. 259 of the
284 run at 480 ticks per quarter note, 20 at 48, and a handful at other
resolutions.

That is a change of habit. *Tales of Destiny* put 94 SEQ on the disc at 48
ticks and kept its **VAB headers** in the executable. Eternia does the reverse:
the sequences are compiled in and the banks are on the disc.

---

## 2. 111 more in `SG/A.D`, and those are the music

`SG/A.D` member 35 is a single 1,015,728-byte run holding **111 SEQ**, of which
110 parse cleanly to an end marker (1,015,162 bytes of them; the one at
`0x401ADA` runs off the end of the event grammar and is listed in
[99](99-open-questions.md)).

These are a different size class entirely: a median of 7,617 bytes and a
largest of 47,187, against a median of 92 for the bank in the executable.

107 of the 111 run at **48 ticks per quarter note** — the same resolution
*Tales of Destiny* used for all 94 of its sequences. Four run at 480.

So the disc carries two sequence banks with two different conventions: the
music, at Destiny's 48 ticks, in the archive; and the effects, at 480 ticks, in
the executable. Somebody changed the export resolution between the two bodies
of work and did not go back.

---

## 3. Thirty-two sample banks, in two families

VAB's magic is stored as the little-endian `long` `0x56414270`, which on disc
reads as the four bytes `p B A V`. All 32 are in `SG/A.D`; there is not one
byte of VAB in the executable.

### The three big ones — version 7

| A.D member | Header | Body | `fsize` | Programs | Tones | Waveforms |
|---:|---:|---:|---:|---:|---:|---:|
| 51 / 52 | 38,944 | 241,936 | 280,880 | 71 | 73 | 46 |
| 53 / 54 | 34,848 | 244,640 | 279,488 | 63 | 78 | 54 |
| 55 / 56 | 44,576 | 195,504 | 240,080 | 82 | 84 | 48 |

Each bank is split across **two consecutive archive members**: the VH header in
one, the VB sample body in the next. In every case
`header + body == fsize` **exactly** — the same relationship *Tales of Destiny*
showed for its eighteen banks, and a clean confirmation that the split is
deliberate rather than incidental.

800,448 bytes of sample data across three banks, for a game whose music is 111
sequences. That is one bank per broad context (field, battle, event, most
likely) rather than one per track.

### The twenty-nine small ones — version 32

`SG/A.D` member 36 is 435,664 bytes and contains **29 VABs packed end to end
with no gaps**, each self-contained (header and body in one file, `fsize`
covering both), and each declaring **4 programs, 4 tones, 4 waveforms**. Their
sizes run from 9,872 to 22,176 bytes and the 29 `fsize` values sum to 435,664 —
exactly the member's length, byte for byte.

The version field reads **32**, not the 7 that every other VAB on this disc and
on the *Destiny* disc uses. Whether 32 is a real format revision, a
Namco-internal marker, or a field being reused for something else is open;
the header layout otherwise parses correctly and the program table sits where
it should, at `+0x20`. [99](99-open-questions.md).

---

## 4. The voice: 217 MB on a sixteen-channel interleave

| File | LBA | Sectors | Bytes | XA sectors | Filler |
|---|---:|---:|---:|---:|---:|
| `XA/E.XA` | 175,714 | 30,944 | 63,373,312 | 25,047 | 5,896 |
| `XA/T.XA` | 206,658 | 48,528 | 99,385,344 | 33,541 | 14,986 |
| `XA/V.XA` | 255,186 | 26,608 | 54,493,184 | 16,716 | 9,891 |

Every XA sector in the three voice files has the same coding byte, `0x00`:
**mono, 37.8 kHz, 4-bit**, no emphasis. Each file uses **sixteen** channel
numbers.

That number is not arbitrary. A 4-bit XA sector holds 4,032 samples, so a mono
37.8 kHz channel consumes 9.375 sectors per second. The PlayStation drive at
double speed delivers 150. **150 / 9.375 = 16 exactly** — a sixteen-way
interleave of 37.8 kHz mono is precisely the double-speed sector budget, and
all sixteen channels can be played at once without the drive ever falling
behind.

*Tales of Destiny* used **eight** channels with coding byte `0x01`: **stereo,
37.8 kHz, 4-bit**. A stereo sector carries 2,016 samples per side, so one
channel consumes 18.75 sectors per second and eight of them come to 150 — the
*same* budget, spent the other way round.

So the change between the two games is not "more voice at a higher rate". Both
discs saturate a double-speed drive exactly. Eternia traded **stereo for
simultaneity**: eight stereo streams became sixteen mono ones, which is what
you want when six party members can talk over each other in a skit and the
voice is going to be panned by the SPU anyway.

### The filler

30,773 sectors inside the three XA files — **11% of the whole disc, 63 MB** —
are not XA at all. They are Form 1 sectors with submode `00`, one every
sixteen, occupying the slot of a channel that had nothing to say at that
moment. `E.XA` runs a full sixteen channels for its first 20,406 sectors and
then drops to fifteen live channels plus one filler for the remaining 10,538.

Those sectors were never cleared, and what is in them is the best leftover on
the disc. [10](10-leftovers.md).

### What the three files are

The filler answers this too. Each file's stale buffers contain only the paths
of its own source material:

| File | Source paths recovered | Reading |
|---|---|---|
| `E.XA` | `mp\scenew.xa\03.xa` … `0d.xa` | **E**vent — scene voice |
| `T.XA` | `mp\chat.wav\skit.xa\01.xa` … `0e.xa` | **T**alk — the skits |
| `V.XA` | `mp\voice.xa\v0.xa` … `vc.xa` | **V**oice — battle and system |

The numbering is hexadecimal and matches the channel numbers, so one source
file is one channel of the interleave. The middle file is the one the series is
known for: Eternia's skits are called `chat` internally, and they got the
largest of the three files, 99 MB.

---

## 5. The silent CD-DA track

`3.DA`, three minutes and two seconds, every byte zero, referenced by nothing.
[02](02-disc.md) §4.

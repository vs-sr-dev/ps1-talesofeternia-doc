# 08 — Movies

Four `.STR` files, 114 MB, 5,578 frames, and nothing surprising in any of them
except how uniform they are.

Tool: [`str_probe.py`](../tools/str_probe.py).
Report: [`movies.txt`](../reports/movies.txt).

---

## 1. The four files

| File | LBA | Sectors | Bytes | Frames | Resolution | Video sectors | Audio sectors | Length |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| `OP.STR` | 149,536 | 19,752 | 40,452,096 | 1,975 | 304×160 | 17,282 | 2,469 | 2:12 |
| `01.STR` | 113,464 | 27,310 | 55,930,880 | 2,728 | 304×160 | 23,897 | 3,410 | 3:02 |
| `02.STR` | 140,774 | 3,056 | 6,258,688 | 305 | 304×224 | 2,672 | 382 | 0:20 |
| `03.STR` | 143,830 | 5,706 | 11,685,888 | 570 | 304×224 | 4,993 | 713 | 0:38 |

`01.STR` is the largest single file on the disc after `M.D` and the `.XA`s. At
55.9 MB and just over three minutes it is a substantial piece of animation for
a 2000 PlayStation release, and it sits before the `MOVIE` directory's other
three on the disc so that it can be read without a long seek from the field
data.

---

## 2. The stream format

Standard Sony STR, exactly as PSY-Q emits it:

```
+0   u16  0x0160        the stream marker
+2   u16  0x8001        chunk type: MDEC video
+4   u16  chunk index within the frame
+6   u16  chunks in the frame
+8   u32  frame number
+12  u32  bytes of bitstream in the frame
+16  u16  width
+18  u16  height
+20  u16  bitstream length in 32-bit units
+22  u16  0x3800        the frame's MDEC bitstream header
+24  u16  quantisation scale
+26  u16  bitstream version
```

Every video sector on the disc carries chunk type `0x8001`, bitstream magic
`0x3800` and **bitstream version 3**. All four movies, all 48,844 video
sectors, one encoder setting.

That is worth stating because *Tales of Destiny* was not like this: its six
`.STR` files used **three different bitstream versions**, and one of them had
no audio at all. Eternia's video was encoded once, by one pipeline, with one
configuration.

**Frame numbering is continuous and complete.** 1,975 distinct frame numbers
from 1 to 1,975 in `OP.STR`; 2,728 from 1 to 2,728 in `01.STR`; and so on. Not
one frame in the 5,578 is missing a chunk.

---

## 3. Video in Form 1, audio in Form 2

The MDEC bitstream travels in **Form 1** sectors with submode `48`
(`RT | DATA`), 2,048 payload bytes each, and the movie's audio is interleaved
between them as **Form 2** XA on channel 1, submode `64`.

The ratio is consistent: 17,282 video to 2,469 audio in `OP.STR` — exactly
**seven video sectors to one audio sector**. Same in the other three.

The audio's coding byte is `0x01`: **stereo, 37.8 kHz, 4-bit**. A stereo
37.8 kHz sector carries 2,016 samples per side, 53.3 ms of sound; 2,469 of them
is 131.7 seconds, and 19,752 sectors delivered at the double-speed rate of 150
per second is also 131.7 seconds. The audio track and the sector budget agree
to the sector, which is the arithmetic that identifies the coding byte's field
order in the first place. (See the note in `tools/str_probe.py`.)

Dividing the same way gives the frame rate: 1,975 frames in 131.7 seconds is
**15 frames per second**, and all four files come out at 14.98–15.00.

So the movies are **stereo** where the in-game voice is mono
([07](07-audio.md)). The video pipeline and the voice pipeline made opposite
choices with the same drive bandwidth, and the reason is obvious in hindsight:
a movie is one stream and can afford both channels, while sixteen simultaneous
voice lines cannot.

---

## 4. Two resolutions

`OP.STR` and `01.STR` are **304×160**; `02.STR` and `03.STR` are **304×224**.

304 is 19 macroblocks of 16 pixels, which is the widest an MDEC frame can be
and still leave the decoder time at 15 fps. The height is the choice: 160 is a
letterboxed 1.9:1, 224 is full-height 4:3.

So the two long movies are cinematic-widescreen and the two short ones are
full-frame. That maps onto what the file numbering implies — `OP` and `01` are
the opening and a major set piece, `02` and `03` are shorter in-game events.

Frame bitstreams run from 676 bytes to 19,084, averaging 12,680 in `OP.STR` and
13,076 in `01.STR`. At 15 fps and 2,048 bytes per sector, a 13,000-byte frame
needs 6.35 sectors and the drive supplies 10 per frame time, so the encoder was
working comfortably inside its budget and the quantiser had room.

---

## 5. Thirteen movies that are not here

The executable's resource table has **seventeen** movie entries, ids 3400 to
3416:

```
OP  01  02  03  04  06  07  09  12  15  19  20  21  22  23  24  25
```

Four of those files exist on disc 1. The other thirteen are on discs 2 and 3,
which this repository does not have — that much is ordinary.

What is not ordinary is the **gaps**. The numbering reaches 25 but only
sixteen numbers are used: **05, 08, 10, 11, 13, 14, 16, 17 and 18 are absent
from the table entirely.** They were never allocated a resource id, so they
were removed from the plan before the resource table was generated, not lost
in mastering.

Nine cutscenes were storyboarded into a twenty-five-slot numbering and did not
survive to the build. [10](10-leftovers.md).

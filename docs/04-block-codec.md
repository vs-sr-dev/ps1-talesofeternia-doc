# 04 — The block codec

*Tales of Eternia* compresses everything with the same in-house LZSS that
Wolf Team shipped on the Super Famicom in 1995 and on the PlayStation in 1997.
Not a descendant of it — **the same code**, recompiled.

The format itself is documented once, for all the games that use it, in
[tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc).
This document is what is specific to this disc: where the decoder is, what the
corpus measures, and the two things Eternia settles that *Destiny* left open.

Reports: [`verify.txt`](../reports/verify.txt),
[`preload-use.txt`](../reports/preload-use.txt).

---

## 1. Where it is

| | Address |
|---|---|
| Dispatcher | `0x800238D4` |
| Read u32 at `+1` (packed size) | `0x800238A8` |
| Read u32 at `+5` (unpacked size) | `0x8002387C` |
| Method 1 — LZSS | `0x80023504` |
| Method 3 — LZSS + run escape | `0x80023690` |
| Method 0 — stored, via `memcpy` at | `0x80076E7C` |

The dispatcher takes a destination and a source, reads the method byte, and
branches:

```
800238D4  addiu sp, sp, -4152        ; 4 KiB of ring on the stack, plus frame
800238EC  jal   0x800238A8           ; a2 = packed size, from +1..+4
800238F8  lbu   v1, 0(s0)            ; v1 = method
80023900  beq   v1, 1  -> 0x80023944 ; method 1
80023904  slti  v0, v1, 2
80023908  beq   v0, 0  -> 0x80023920
8002390C  addiu v0, zero, 3
80023910  beq   v1, 0  -> 0x80023930 ; method 0
80023914  addiu v0, zero, -1         ; anything else: return -1
80023920  beq   v1, v0 -> 0x80023964 ; method 3
```

The ring is 4,096 bytes of stack frame (`addiu sp, sp, -4152` — 4,096 for the
ring, 56 for the frame), rebuilt from scratch on every call, exactly as on the
*Destiny* disc.

---

## 2. It is the same machine code

Line the two decoders up against *Tales of Destiny*'s and the prologues are
identical, word for word:

| | Eternia, 2000 | Destiny, 1997 | Identical prefix |
|---|---|---|---|
| method 1 | `0x80023504` | `0x80150BB0` | **53 words / 212 bytes** |
| method 3 | `0x80023690` | `0x80150D4C` | **50 words / 200 bytes** |

That prefix is the whole of the dictionary setup: the zero loop, the 256-
iteration `(i, 0x00)` loop, the 256-iteration `(i, 0xFF)` loop, and the cursor
initialisation. Not one instruction differs — and these routines contain no
`lui`/`addiu` address pairs, so there is nothing for a relocation to change.
Identical output from the same compiler means identical input.

The divergence starts at the token loop, and it is register allocation, not
logic: Destiny's method-3 routine keeps its flag register in `t5` and its ring
cursor in `t2` where Eternia's uses `t4` and `t1`, and Destiny has one extra
`addu` in the refill path. Different builds of one source file, three years
apart.

```
80023504  addu  t0, zero, zero          ; both games, byte for byte
80023508  addiu v1, zero, 4078          ;   RING - 18, method 1's cursor
8002350C  addu  v0, a3, t0
80023510  sb    zero, 0(v0)             ;   clear 0x0000..0x0FED
...
8002352C  sb    t0, 0(v1)               ;   i, 0x00, i, 0x00, i, 0x00, i, 0x00
80023530  addiu v1, v1, 1               ;   x 256
...
80023584  sb    t0, 0(v1)               ;   i, 0xFF, i, 0xFF, i, 0xFF, i
80023588  addiu v1, v1, 1               ;   x 256
...
800235C8  addiu v0, zero, 4096
800235CC  addiu t1, v0, -18             ;   cursor = RING - F
```

Method 3's copy is the same with `4079` and `-17`, because the run escape
spends the all-ones length code and its longest match is 17.

---

## 3. The corpus

Every block reachable from the four archive indices, decoded:

| Archive | Members | Containers | Blocks | Packed | Unpacked | Ratio | Wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| `DAT/M.D` | 903 | 1,806 | 14,200 | 178,601,827 | 404,217,476 | 2.26× | 5 |
| `DAT/B.D` | 1,285 | 1,285 | 6,757 | 24,602,477 | 78,954,782 | 3.21× | 0 |
| `FIELD/F.D` | 30 | 0 | 11 | 999,470 | 1,466,452 | 1.47× | 0 |
| `SG/A.D` | 58 | 9 | 86 | 476,537 | 1,293,136 | 2.71× | 0 |
| **total** | | | **21,054** | **204,680,311** | **485,931,846** | **2.37×** | **5** |

By method: **0 → 969, 1 → 5,805, 3 → 14,280.**

Compare *Destiny*: 6,638 blocks, 148.7 MB → 464.8 MB, 3.13×, methods 1 and 3
only. Eternia packs three times as many blocks at a worse ratio, and the
reason is visible in [06](06-graphics.md) — a large share of the corpus is the
same eight images over and over, and repeating an already-compressed block
does not compress any further.

---

## 4. What Eternia settles

### 4.1 Method 0 works here, and it is used

The *Destiny* analysis found the stored path unreachable in practice and
mis-wired if it ever were: its dispatcher handed the copy the *packed* size as
a count and a pointer to the **block header** as the source, so a stored block
would have emitted its own nine header bytes in front of the data. No block on
that disc had method 0, so nothing ever caught it.

Eternia's dispatcher:

```
80023930  addu  a0, s1, zero        ; destination
80023934  jal   0x80076E7C          ; memcpy
80023938  addiu a1, s0, 9           ; source = block + 9   <-- past the header
```

The source pointer is correct. The count is still the packed size read at
`+1`, not the unpacked size at `+5` — but for a stored block those are the same
number, and on this disc they always are: **all 969 method-0 blocks have
`packed == unpacked`.**

All 969 are in `DAT/B.D`, all at member `/0/` of their container, and all tiny
— 16, 24 or 28 bytes. The packer emits a stored block when the payload is too
small to be worth a token stream. So the path that was dead in 1997 is live in
2000, and the pointer bug that would have broken it is gone. Whether it was
fixed deliberately or fell out of a rewrite, the code no longer has it.

### 4.2 Five blocks overrun by exactly one byte

Of 21,054 blocks, five produce 66,081 bytes where their header declares 66,080:

| Archive | Member | Path | Method | Packed | Declared | Produced |
|---|---:|---|---:|---:|---:|---:|
| `M.D` | 1 | `/3/` | 3 | 33,149 | 66,080 | 66,081 |
| `M.D` | 8 | `/3/` | 3 | 25,131 | 66,080 | 66,081 |
| `M.D` | 9 | `/3/` | 3 | 18,622 | 66,080 | 66,081 |
| `M.D` | 10 | `/3/` | 3 | 11,329 | 66,080 | 66,081 |
| `M.D` | 11 | `/3/` | 3 | 15,580 | 66,080 | 66,081 |

All five are 256×256 8bpp TIMs with a 256-colour palette — 8 + 524 + 65,548 =
66,080 bytes, and the TIM's own internal lengths tile that exactly. All five
end in a run of `0xFF`, and the last four bytes of all five streams are the
same run-escape token. The extra byte is one more `0xFF` past the end of a
structure that is otherwise complete.

The console does the same thing. Both compressed loops run until the *input*
is exhausted (`sltu v0, a1, a2` against the end of the stream), never until
the output reaches `+5`, so the hardware also writes the 66,081st byte. It
lands one byte past a 66,080-byte staging buffer. Nothing on the disc suggests
this was ever noticed.

This is a packer bug, not a decoder bug: the encoder chose a run one longer
than it needed for the tail and wrote the correct length into the header
anyway.

---

## 5. Does the synthetic dictionary earn its keep?

The PlayStation dialect's distinguishing feature is that the ring is not empty
when the first token is read: 2,048 bytes of `(i, 0x00)` pairs, 1,792 bytes of
`(i, 0xFF)` pairs, and zeros the rest of the way to the cursor. That much is
what the decoder *builds*. Whether the packer *uses* it is a separate question,
and this disc is large enough to answer it.

`tools/preload_use.py` decodes every block while recording, for each ring
address, whether it was read before anything in that block had written to it —
a genuine read of the preload rather than of the block's own output.

Over all 20,085 compressed blocks — 1,039,128 preload byte reads:

| Region | Range | Reads | Share | Distinct addresses used |
|---|---|---:|---:|---|
| `(i, 0x00)` pairs | `0x0000`–`0x07FF` | 204,808 | 19.71% | 1,297 of 2,048 |
| `(i, 0xFF)` pairs | `0x0800`–`0x0EFF` | 76,819 | 7.39% | 704 of 1,792 |
| zeroed tail, below the cursor | `0x0F00`–`0x0FFF` | 757,501 | 72.90% | **36** of 256 |

**Every one of the 20,085 blocks reads the preload at least once.** Not one is
self-contained.

Three quarters of those reads come from the *zeroed tail* — and from only 36
distinct addresses out of 256, clustered in the last few bytes below the
cursor. That is the packer's cheap way of emitting a short run of zeros at the
head of a block, and it needs no synthetic table at all, only a cleared ring.
The two synthetic halves together account for 27% of the reads, but they spread
over 2,001 distinct addresses, so they are doing the thing they were designed
for.

**No block reads at or above its own write cursor.** Across the whole corpus,
zero. Those seventeen or eighteen bytes are whatever the stack happened to
hold, and a block that touched them would decode differently on every call;
none does. The same was true on the *Destiny* disc, and it is worth restating
because it is the one property of this format that could silently make a
decoder non-deterministic.

And the negative control:

```
correct preload                    707 blocks    658 decode to a valid TIM
empty ring                         707 blocks    113
preload without the 0xFF half      707 blocks    658
correct preload, cursor at 0       707 blocks    566
```

An empty ring costs 545 of 658 images. Getting the cursor wrong costs 92. But
deleting the entire `(i, 0xFF)` half changes **nothing** for that sample — the
sample is TIMs, and TIM pixel data never happens to match the `0xFF` pattern.
Both statements are true at once: the `0xFF` half is used by the corpus as a
whole, and it does no work at all for images.

The control matters because **a wrong dictionary still produces the right
length**. A back-reference copies as many bytes as its length code says
whatever it copies, so a decoder with a garbage ring passes a length check
without a murmur. The only test that separates them is semantic: decode, then
ask whether the result is still a structure the console recognises — here, a
TIM whose CLUT and image blocks tile the buffer exactly and whose rectangles
fit in video memory. Those fields sit thousands of bytes into the output, past
the point where every byte has been through the ring.

---

## 6. What this adds to the shared specification

Three things that could not be said from *Phantasia* and *Destiny* alone:

1. **The format survived to 2000, unchanged.** Third title, third build,
   same nine-byte header, same nibble order, same preload, same cursor
   arithmetic, and 212 bytes of identical machine code.
2. **The stored path is real.** Section 5 of the specification said method 0
   "has never been exercised" and described the source-pointer bug. Eternia
   exercises it 969 times and does not have the bug.
3. **The preload is used, unevenly.** The `(i, 0x00)` half and the zeroed tail
   do nearly all the work; the `(i, 0xFF)` half is used but marginal, and for
   image data specifically it is dead weight.

All three are folded back into
[tales-blockcodec-doc](https://github.com/vs-sr-dev/tales-blockcodec-doc).

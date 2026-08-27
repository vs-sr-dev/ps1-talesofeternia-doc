# 05 — Containers and the index

There are 48 files on the disc and four of them hold almost everything. Nothing
inside those four is named, typed or self-describing. What divides
`DAT/M.D` into 903 maps is an array of integers; what divides a map into its
pieces is another array of integers; and the only way to tell one kind of array
from the other is arithmetic.

Tools: [`toe_index.py`](../tools/toe_index.py),
[`toe_arc.py`](../tools/toe_arc.py).
Report: [`exe-map.txt`](../reports/exe-map.txt).

---

## 1. The four archives and their indices

| Archive | Bytes | Members | Index lives in | At |
|---|---:|---:|---|---|
| `DAT/M.D` | 178,847,780 | 903 | the executable | `0x80010974` |
| `DAT/B.D` | 24,734,468 | 1,289 | **`DAT/B.B`, on the disc** | — |
| `FIELD/F.D` | 27,586,560 | 30 | the executable | `0x800C2960` |
| `SG/A.D` | 12,595,820 | 58 | the executable | `0x80011794` |

An index is a bare array of `u32` byte offsets with no header, no count and no
magic. The last entry is the size of the archive, so `n` entries describe
`n − 1` members and every member's length is the difference between consecutive
entries. All four end exactly on their archive's size:

```
M.D   904 entries  last 0x0AA90024   archive 178,847,780   exact
A.D    59 entries  last 0x00C0326C   archive  12,595,820   exact
F.D    31 entries  last 0x01A4F000   archive  27,586,560   exact
B.D  1290 entries  last 0x01796B04   archive  24,734,468   exact   (from B.B)
```

`M.D`'s index is 3,616 bytes and sits 372 bytes into the loaded image, in front
of any code. Delete `SLPS_030.50` and 178 MB of the disc becomes unaddressable
— the same structural fact as on the *Tales of Destiny* disc, where five such
tables covered 131 MB.

**Except for `B.D`.** Its index is a file, `DAT/B.B`, 5,160 bytes, resource id
1899. That is the interesting half: *Destiny* compiled every directory into the
executable, Eternia moved one of them out onto the disc — and left the old
compiled copy behind. That copy is still at `0x800A7360`, still 1,290 entries,
and it no longer describes the archive: 1,289 of its 1,290 entries are wrong,
by between 20 and 88 bytes. See [10](10-leftovers.md) for the demonstration.

`FIELD/F.D` is the only archive whose members are **2048-byte aligned** — all
31 offsets are exact multiples of a sector, because the world map is read
straight from the drive into memory without a copy.

---

## 2. The container

A member is usually not a leaf. Inside it there is a container, and containers
nest.

```
u32  count
u32  table[...]        offsets relative to the container's first byte
```

There is no magic and no type field, and there are **two layouts** that a
`count` alone cannot distinguish:

| Layout | Table | Self-check |
|---|---|---|
| *offsets* | `u32 offset[count]` | `offset[0] == 4 + 4 * count` |
| *pairs* | `{u32 offset, u32 length}[count]` | `offset[0] == 4 + 8 * count` |

The check is the whole of the format. `offset[0]` is always the first byte
after the table, so `4 + n·count` identifies `n`, and `n` identifies the
layout. It works because the two candidate values can only coincide when
`count == 0`, which never occurs.

In the *offsets* layout a member runs to the start of the next present member,
and the last one runs to the end of whatever the container was handed — so a
container does not know its own length and must be told. In the *pairs* layout
every member states its own length and consecutive members are padded to a
4-byte boundary.

**`DAT/M.D` uses offsets throughout. `DAT/B.D` uses pairs throughout.** Both
layouts are in the same build, in archives that sit next to each other in the
same directory, written by the same team. *Tales of Destiny* also had two
container variants; this is the same split, kept.

### Absent members

In the *offsets* layout, an offset of **0 means the member is not present**.
Zero is unambiguous because it would otherwise point at the container's own
count field, which can never be a member. A map's data container is nine fixed
slots, of which a typical map fills five or six:

```
count 9   offsets 0x28  0x23E0  0x23F0  0  0  0x241C  0x3824  0x3A84  0
                                        ^  ^                         ^
                                        slots 3, 4 and 8 are empty
```

A walker that treats 0 as an offset produces negative lengths and stops. This
cost real time; it is why `toe_arc.py` says so in its own docstring.

---

## 3. What a map looks like

`DAT/M.D` member 0, walked to the leaves:

```
/                container  254,160 bytes  5 members, offsets
  /0/            container  144,620         18 members, offsets
    /0/0/        raw             36
    /0/1/        block       13,745 -> 29,920   method 3    4bpp 248x240 TIM
    /0/2/        block       13,680 -> 29,920   method 3    4bpp 248x240 TIM
    ...                                                     (eight of these)
    /0/8/        block        3,793 -> 11,616   method 3    4bpp 240x96 TIM
    /0/9/  ..  /0/17/                                       per-map 4bpp TIMs
  /1/            block       57,881 -> 66,080   method 3    8bpp 256x256 TIM
  /2/            block       24,846 -> 66,080   method 3    8bpp 256x256 TIM
  /3/            block       19,875 -> 62,496   method 3    8bpp 256x240 TIM
  /4/            block        6,875 -> 15,732   method 3    the map's data
```

Five slots, and they are the same five slots in every map:

| Slot | Contents |
|---|---|
| `/0/` | a sub-container of 4bpp sprite sheets — sprites first, then per-map extras |
| `/1/`…`/n−1/` | 8bpp 256×256 texture pages, one to five of them |
| last | one compressed block that decodes to **another container**, nine slots, holding the map's geometry, its event script and its Shift-JIS text |

The last slot is where the whole game script lives. [09](09-text.md).

`/0/0/` is 36 bytes of `u16`s and it is not compressed:

```
0001 0002 0003 0004 0005 0006 0007 0013
02DA 019E 010D 028C 0209
0008 0009 000A 000B 0000
```

A run of small ascending ids, a run of larger ones, another ascending run. It
is a per-map manifest of some kind — which sibling goes where, most likely —
and it is not decoded here. [99](99-open-questions.md).

---

## 4. What a battle set looks like

`DAT/B.D` member 0, in the *pairs* layout:

```
/            container  99,664 bytes   3 members, pairs
  /0/        block  21,928 -> 33,312   method 1
  /1/        block  15,588 -> 33,824   method 1
  /2/        block  62,087 -> 115,812  method 1
```

Members are 3 or 4 pairs, and unlike the maps they use **method 1**, the
variant without the run escape. The split across the corpus is almost total:

| Archive | method 0 | method 1 | method 3 |
|---|---:|---:|---:|
| `DAT/M.D` | — | 6 | 14,194 |
| `DAT/B.D` | 969 | 5,788 | — |
| `FIELD/F.D` | — | 11 | — |
| `SG/A.D` | — | — | 86 |

`B.D` and `F.D` were packed with the run escape off, `M.D` and `A.D` with it
on — two different packer invocations that nobody ever unified.

The six method-1 blocks inside `M.D` are the only crossover on the disc, and
they are not scattered. They are the `/1/` and `/2/` texture pages — and only
those — of **maps 391, 392 and 398**, three rooms of the same dungeon
(`地下研究室`, the underground laboratory, with `地下水槽室` and the 1F hall
either side of them at 390 and 393). Six 256×256 8bpp texture pages out of
14,200 blocks went through the packer with the run escape switched off, and the
three maps they belong to are consecutive work. That is one asset batch,
re-exported once by someone whose tool was configured differently, and nobody
noticed because the decoder handles both.

The 969 stored blocks are all in `B.D`, all at `/0/`, all 16 to 28 bytes.
[04](04-block-codec.md).

---

## 5. The nine-slot map data container

Decoding `M.D` member 0's `/4/` gives a 15,732-byte buffer whose first bytes
are `09 00 00 00 28 00 00 00 …` — a nine-slot *offsets* container, nested one
level below the compression:

| Slot | Bytes | First bytes | Reading |
|---|---:|---|---|
| 0 | 9,144 | `64 00 00 00 E9 0E 18 00` | map geometry / collision |
| 1 | 16 | `30 00 00 00 00 …` | a header of some sort |
| 2 | 44 | `43 41 01 00 01 04 04 01` | — |
| 3, 4 | — | — | absent |
| 5 | 5,128 | `22 02 00 C0 00 02 10 20` | — |
| 6 | 608 | `23 00 00 00 14 0F 10 10` | entity or event table |
| 7 | — | | absent, in this map |
| 8 | — | | absent, in this map |

The Shift-JIS text is inside these slots, not in a slot of its own. Which slot
varies by map — `/4/` in some, `/5/` or `/6/` in others — so the nine slots are
a fixed schema of which only some are populated, rather than a list.

Decoding the individual slots is the largest piece of unfinished work in this
repository. [99](99-open-questions.md).

---

## 6. Summary of the addressing chain

To find one line of dialogue on this disc you need, in order:

1. `SLPS_030.50` at `0x80010974` — the 904-entry `M.D` index → a map's extent;
2. an *offsets* container at the head of that extent → the map's slots;
3. the last slot, a method-3 block → 6 to 30 KB of decompressed map data;
4. an *offsets* container at the head of **that** → nine schema slots, some
   absent;
5. a NUL-terminated Shift-JIS string somewhere inside one of them.

Five levels, no names, no magic numbers, and one of the five is a 178 MB file
addressed from a table that only exists inside the program.

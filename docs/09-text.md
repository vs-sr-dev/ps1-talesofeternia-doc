# 09 — Text and the font

The script is not in a file. It is inside the maps, uncompressed Shift-JIS
sitting among the map's own binary structures, and the font that draws it is
compiled into the executable — all of it, every kanji.

Tools: [`toe_text.py`](../tools/toe_text.py), [`toe_font.py`](../tools/toe_font.py).
Reports: [`script-census.txt`](../reports/script-census.txt),
[`font-table.txt`](../reports/font-table.txt),
[`debug-room.txt`](../reports/debug-room.txt).

---

## 1. Where the script lives

Every one of the 903 members of `DAT/M.D` has, as its last slot, a compressed
block that decodes to a nine-slot container ([05](05-containers-and-index.md)).
The dialogue is inside those slots as plain NUL-terminated Shift-JIS, mixed in
with geometry and event data. There is no string table, no offset array, no
length prefix — just text where the script compiler put it.

Walking all 903 maps, decoding every non-TIM block and keeping every
NUL-terminated Shift-JIS run of three characters or more that contains at least
one non-ASCII character:

```
900 of 903 maps carry text
78,821 strings
380,803 characters
```

That is a floor, not a count: the heuristic drops short strings and rejects
anything the terminator test does not like, and a small number of false
positives survive it. But it is the right order of magnitude, and it is
**disc 1 of three**.

The strings read as you would expect:

```
map  20   こんなに・・・  小さかったかな  おめぇが  デカくなったんだよ
map  50   レグルスの丘
map 450   オレのマリアちゃんに船室を  取り付けてやりてぇんだが・・・
map 700   アイフリードの墓 / 和風お化け屋敷
map 860   インフェリアの海も  つまるところ海は海だな
```

`▼` (Shift-JIS `0x81A5`) appears inside lines as a control marker — a page
break or a wait-for-input, on the evidence of where it falls.

*Tales of Destiny* put its script in the same place, in the same way, and
counted 538,900 strings across 1,311 map extents on a single disc. Eternia's
first disc has a seventh of that and three times the voice. The script did not
get smaller; it moved into `XA/T.XA` and `XA/E.XA`.

---

## 2. The font: 3,426 glyphs, all of them in the executable

At `0x80099698` the executable stops being data tables and becomes a typeface,
and it does not stop until `0x800A6F38`: **54,816 bytes, 3,426 glyphs**, in two
arrays of identical sixteen-byte records.

```
+0        u8    bit 7 = a flag; bits 0-6 = advance width, 2 to 11 pixels
+1 .. +15       121 bits of 1bpp bitmap, LSB first within each byte,
                eleven pixels per row, eleven rows
```

Eleven by eleven is 121 bits and fifteen bytes are 120, so **the bottom-right
pixel of every cell has nowhere to live** and reads as clear. It is a
deliberate squeeze: 16 bytes per glyph, one of them the width, and one pixel
sacrificed to make the arithmetic a shift rather than a multiply.

The bitmap is **right-aligned in the cell** and the advance byte says how far
the cursor then moves — a real proportional font:

```
0x8260  'Ａ'  advance 7        0x8281  'ａ'  advance 6        0x889F  '亜'  advance 11
  ...........                    ...........                   ##########.
  ......#....                    ...........                   ...#.#.....
  .....#.#...                    ...........                   ...#.#.....
  .....#.#...                    ...........                   #########..
  ....#...#..                    ......###..                   #..#.#..#..
  ....#...#..                    .....#.....                   #..#.#..#..
  ....#####..                    .....####..                   #..#.#..#..
  ...#.....#.                    .....#...#.                   #########..
  ...#.....#.                    .....#...#.                   ...#.#.....
  ...#.....#.                    ....#####..                   ...#.#....#
  ...........                    ...........                   ##########.
```

| Array | Address | Glyphs | Bytes | Advances |
|---|---|---:|---:|---|
| kana, Latin, punctuation | `0x80099698` | 418 | 6,688 | 2 to 11 px, mostly 6–11 |
| kanji | `0x8009B338` | 3,008 | 48,128 | 11 px for 2,924 of them |

Bit 7 of the advance byte is set on 526 of the 3,426 glyphs. It is not part of
the width and it is not the missing 121st pixel — `す` and `ず` differ in
exactly three bits, both in rows 0 and 1, and `ず` is flagged where `す` is not,
so the flag cannot be carrying a bottom-right pixel. Flagged glyphs are
markedly more likely to have ink in the bottom-right of the cell (68.7% against
45.6%), which suggests a spacing or overlap hint, but that is inference.
[99](99-open-questions.md).

---

## 3. Shift-JIS to glyph index

Two tables of intervals, walked by the lookup at `0x800286xx`:

```
u16  first Shift-JIS code of the interval
u16  glyph index of that first code

index = base[i] + (sjis - start[i])
```

`0x800995CC` holds thirteen intervals for the non-kanji planes, followed by six
zeroed slots that nothing uses:

| Shift-JIS | Index | Characters |
|---|---:|---:|
| `0x8140` 　 | 0 | 63 |
| `0x8180` ÷ | 63 | 45 |
| `0x81B8` ∈ | 108 | 8 |
| `0x81C8` ∧ | 116 | 7 |
| `0x81DA` ∠ | 123 | 15 |
| `0x81F0` Å | 138 | 8 |
| `0x81FC` ◯ | 146 | 1 |
| `0x824F` ０ | 147 | 10 |
| `0x8260` Ａ | 157 | 26 |
| `0x8281` ａ | 183 | 26 |
| `0x829F` ぁ | 209 | 83 |
| `0x8340` ァ | 292 | 63 |
| `0x8380` ム | 355 | 63 |

`0x80099618` holds thirty-two more, one per Shift-JIS half-row from `0x889F` to
`0x9840`, each covering exactly 94 characters, with no gaps.

`0x889F` to `0x989E` is **the whole of JIS X 0208 level 1 and not one character
of level 2**. The game can print 亜 through 亙 and nothing rarer. Thirty-four
of the 3,008 slots are the unusable `0x**7F` positions inside each half-row and
carry nonsense advance bytes; the rest are real glyphs.

That is a very different arrangement from *Tales of Destiny*, whose text
document describes a per-file glyph inventory and an unsolved indexing scheme.
Eternia does the simple thing — ship the entire level-1 font, index it with
45 intervals — and pays 55 KB of a 794 KB executable for it.

---

## 4. The UI's own vocabulary

Immediately before the glyph arrays, at `0x80099440`, there is a run of
Shift-JIS that is not a font and not a message pool. It is a list of the kanji
the interface itself needs, in the order the menus use them:

```
技術作戦装備隊列称号属性力体格敏捷幸運攻撃斬突防御命中回避特最大闘復
雨燕華牙臥解改気脚逆極駆空剣拳虎光功荒剛沙殺三散四子獅治秋襲蹴掌昇神
刃生千閃双他鷹弾地爪底天撞毒波破縛八発飛舞封風壁歩方鳳翻魔滅猛癒葉雷
竜龍烈連凰吼消費表示出振動確認令武器盾頭道具食品新適貴重裂真王翔落瀑
図鑑点穴態腕買売店水火闇氷元時無決定名前入差込口劇知晶霊活絶料理設常
必要材実行選択変更誰除度操
```

It reads in three movements. First the status screen — 技術 technique, 作戦
strategy, 装備 equipment, 隊列 formation, 称号 title, 属性 attribute, then the
stat abbreviations 力体格敏捷幸運 and the combat ones 攻撃斬突防御命中回避.

Then, from 雨燕 onward, a long block that is nothing but **the kanji that
appear in technique names**: 剣 sword, 拳 fist, 虎 tiger, 鳳 phoenix, 龍 and 竜
dragon, 閃 flash, 斬 slash, 烈 fierce, 魔 demon, 滅 annihilate. Sorted, so it
was generated by a tool that collected the characters used by the technique
name table and emitted the distinct set.

Then back to interface words — 図鑑 encyclopedia, 買 buy, 売 sell, 店 shop,
料理 cooking, 晶霊 *craymel*, 選択 select.

Before it sits a table of small integers, `04 03 04 06 06 07 07 03 04 04 05
06 03 05 03 07 06 06 …`, which is the same width data the font records carry —
a second copy, in glyph order, for whatever code needs widths without touching
the font.

And immediately after the version stamp, at `0x80098FC0`:

```
◯いのまたむつみ
◯2000 NAMCO LTD., ALL RIGHTS RESERVED
```

**Mutsumi Inomata**, the character designer, credited by name in the title
screen's copyright line, three bytes after the compiler's `__DATE__`.

---

## 5. The other text pools

Five of the twelve `DAT/*.BIN` overlays carry Shift-JIS of their own:

| File | Bytes | Holds |
|---|---:|---|
| `IN.BIN` | 5,136 | the **name-entry grid** — あいうえおぁぃぅぇぉ / アイウエオァィゥェォ / かきくけこがぎぐげご …, in the exact layout the input screen draws |
| `MB.BIN` | 5,596 | `モンスター図鑑` — the monster encyclopedia: 攻撃属性, 防御属性, 落とすアイテム, plus a 258-entry index into `SG/A.D` member 46 |
| `N.BIN` | 132,992 | the largest text pool on the disc outside the maps, and a code overlay besides — the system messages |
| `IB.BIN` | 4,736 | `コレクター図鑑` — the collector's encyclopedia |
| `D.BIN` / `I.BIN` | 4,208 each | the character parameter tables — see [10](10-leftovers.md) |

`N.BIN` is also where the disc-swap prompts live, which is the other half of
the routine in [03](03-executable.md) §6:

```
DISC 3 に交換して下さい。
DISC 2 に交換して下さい。
DISC 1 に交換して下さい。
正しいディスクをセットしてください。
ディスクを入れ直してください。
```

`FIELD/SEAC.BIN`, `FIELD/SEAI.BIN`, `FIELD/ORVS.BIN` and `FIELD/RACE.BIN` also
open with Shift-JIS string pools in front of their code — destination lists,
mostly:

```
ORVS.BIN   セイファート観測所  中継基地  シゼル城  ネレイドの迷宮
SEAC.BIN   闇の洞窟  アジト5  アジト4  アジト3  アジト2  アジト1  アイフリードの台座
RACE.BIN   NEXT  TIME  : やめる  : つづける
```

---

## 6. What is still unread

The strings are recovered; the **script** is not. Nothing here decodes the
opcodes that decide which line is spoken when, which voice channel plays with
it, or where the `▼` markers hand control back. That, and the nine-slot map
schema they live in, is the largest piece of unfinished work in this
repository. [99](99-open-questions.md).

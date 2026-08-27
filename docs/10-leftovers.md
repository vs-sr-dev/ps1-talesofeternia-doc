# 10 — Leftovers

Seven things on this disc were not meant to be found. In rough order of how
much they say:

1. a complete **developer debug room**, in Japanese, as map 0 of `DAT/M.D`,
   including a message one developer left for their colleagues;
2. **63 MB of uncleared mastering buffers** inside the XA files, carrying the
   directory tree of the machine that authored the voice;
3. a **stale copy of the `B.D` directory** still compiled into the executable,
   describing an archive that no longer exists;
4. **`DEBUG.TXT`** — a file the game looks for and this disc does not have;
5. a **second catalogue number set**, `SLPS-03045/46/47`;
6. **nine cutscenes** that were numbered and then cut;
7. **debug `printf` format strings** left in three shipped mini-game overlays.

Reports: [`debug-room.txt`](../reports/debug-room.txt),
[`leftovers.txt`](../reports/leftovers.txt),
[`exe-map.txt`](../reports/exe-map.txt).

---

## 1. Map 0 is a debug room

`DAT/M.D` member 0 is a map like any other — the same eight sprite sheets, the
same three texture pages, the same nine-slot data container. Its script is
this:

**Party editor**

```
パーティーは  六人  までだ            the party can hold up to six
わたしは  仲間にする?                 join the party?
   はい / いいえ                      yes / no
仲間になった。 / んじゃね。           joined / see you
パーティーに一人しかいないよ。        there is only one person in the party
パーティーからはずれた。              removed from the party
```

**Craymel grant** — the game's elemental spirits, by element:

```
晶霊ゲットだぜ!!                      got the craymel!!
1.その他  2.水  3.風  4.火            other / water / wind / fire
1.その他  2.地  3.氷  4.雷            other / earth / ice / lightning
1.光  2.闇  3.元  4.時                light / dark / origin / time
持てる人が居ないよ                    nobody can carry it
それは持ってるじゃん                  you already have that one
```

**Special forms**

```
1.熊  2.子キール  3.子メルディ  4.昔シゼル
bear / young Keele / young Meredy / Shizel of the past
回復!!                                heal!!
```

**Item, cooking, encyclopedia and auction**

```
1. アイテムと料理関係                 items and cooking
2. モンスター図鑑フラグ設定           monster encyclopedia flags
3. オークションメニュー呼び出し       call the auction menu
4. 「C.ケイジ」メニュー呼び出し       call the Craymel Cage menu

1.すべてのアイテムを取得(15)          get every item
2.インフェリアの料理おぼえる          learn the Inferia recipes
3.セレスティアの料理おぼえる          learn the Celestia recipes
4.その他の料理おぼえる                learn the other recipes
モッテケドロボウ!!(  種類)            TAKE IT, THIEF!!  (n kinds)
おぼえとけ!! / おぼえてるだろ?        learn it!! / you know it already, right?

1. すべてのモンスターと遭遇           encounter every monster
2. すべてのモンスターを鑑定           identify every monster
3. すべてのフラグを設定 / クリア      set / clear every flag

オークションテスト                    auction test
C.ケイジメニュー呼び出しテスト        craymel cage menu call test
OFF SWITCH 0〜2048                    a 2,048-entry event-flag editor
```

And, sitting in the middle of it:

```
もういいかげんにしてくれよ。
君達のやりたいことは人に
押し付けないで、自分達で
やってくれないかな
```

> *Give me a break already. Could you please stop pushing the things you want
> to do onto other people and do them yourselves?*

Somebody maintained the debug room, somebody else kept asking them to add
things to it, and they wrote that into the map and shipped it on the retail
disc.

The room is complete and consistent with the rest of the game: `晶霊` is the
game's own word for craymels, `C.ケイジ` is the Craymel Cage, `インフェリア`
and `セレスティア` are the two worlds, and the four special forms — bear, child
Keele, child Meredy, Shizel of the past — are exactly the four extra entries in
the character table (§8).

Whether it is *reachable* on a retail console is not established here. Nothing
prevents map 0 from being loaded; whether any code path asks for it is a
question the map-loading logic would have to answer. `DEBUG.TXT` (§4) is the
obvious candidate for the switch.

Full dump: [`debug-room.txt`](../reports/debug-room.txt).

---

## 2. The build machine, recovered from 63 MB of dirty buffers

The three `.XA` files are mastered on a sixteen-channel interleave. Where a
channel had nothing to say, the authoring tool wrote a Form-1 sector with
submode `00` in its slot — 30,773 of them, 63,023,104 bytes, **11% of the whole
disc** — and it did not clear its buffer first.

Sweeping every one of those sectors for path-shaped strings recovers the source
tree, and each file's filler contains *only* its own sources:

```
XA/E.XA    mp\scenew.xa\03.xa  04  05  08  09  0d
XA/T.XA    mp\chat.wav\skit.xa\01  06  07  09  0a  0b  0e
XA/V.XA    mp\voice.xa\v0  v1  v2  v4  v5  v8  vb  vc
```

with counts:

| Occurrences | Path |
|---:|---|
| 6,869 | `mp\chat.wav\skit.xa\09.xa` |
| 2,182 | `mp\chat.wav\skit.xa\0e.xa` |
| 1,900 | `mp\voice.xa\vb.xa` |
| 1,706 | `mp\voice.xa\v0.xa` |
| 1,064 | `mp\chat.wav\skit.xa\0a.xa` |
| 986 | `mp\scenew.xa\0d.xa` |
| … | (21 distinct paths in all) |

The numbering is hexadecimal and matches the channel numbers, so **one source
file is one channel of the interleave** and the occurrence count is that
channel's silent-sector count.

That names all three archives at once: `E` is `scenew` — event scenes; `T` is
`chat`, the **skits**, which is what the series calls them and evidently what
Namco called them internally; `V` is `voice`, the battle and system lines.

It also dates the tooling: `chat.wav` is a directory name of the form a Windows
build would produce, `mp\` is a two-letter project root, and the whole tree is
flat and short in a way that suggests it was not the artists' working
directory but a staging area the mastering tool was pointed at.

---

## 3. The directory that stopped being true

`DAT/B.D` is addressed from `DAT/B.B`, a 5,160-byte file on the disc. The
executable *also* contains a 1,290-entry copy of the same table at
`0x800A7360` — and it is wrong:

```
B.D*  exe 0x097B60  va 0x800A7360   1290 entries  last 0x01796AF0
B.D   disc DAT/B.B                  1290 entries  last 0x01796B04   archive 24,734,468  exact

the executable's copy differs from B.B in 1289 of 1290 entries, by 0..88 bytes
```

Only the first entry — which is zero — still agrees. The differences are not a
constant offset; they grow irregularly, which is what happens when members are
re-exported and each one changes size a little.

The demonstration is one line of code. Read the first byte of `B.D` at every
offset the two tables give:

| Index used | First byte of the member |
|---|---|
| `DAT/B.B` | 7 ×615, 4 ×340, 2 ×103, 1 ×94, 3 ×74, 10 ×47 … — all small container counts |
| the executable's copy | 0 ×466, 19 ×137, 255 ×91, 248 ×53, 143 ×36 … — noise |

So `B.B` is live and the compiled copy is a fossil. And it is a fossil of a
specific thing: **an earlier build in which `B.D`'s directory was compiled into
the executable, the way all five of *Tales of Destiny*'s were.** Somebody moved
that one table onto the disc, gave it resource id 1899, wired the loader to
read it — and never deleted the array it replaced. Five kilobytes of dead
directory have been riding along ever since.

The other three archives still have their indices compiled in
([05](05-containers-and-index.md)), so this is the transition caught in the
act, half-finished.

---

## 4. `DEBUG.TXT`

```
0x800118A0  \DEBUG.TXT;1
```

referenced from `0x8002BBB8`, immediately after the disc-identification loop:

```
8002BBB4  addiu a0, sp, 16
8002BBB8  lui   a1, 0x8001
8002BBBC  jal   0x80080B6C          ; does this file exist?
8002BBC0  addiu a1, a1, 6304        ; "\DEBUG.TXT;1"
8002BBC4  beq   v0, zero, 0x8002BBDC
8002BBC8  lui   v1, 0x800D
8002BBCC  lhu   v0, 13392(v1)       ; the flag word at 0x800D3450
8002BBD4  ori   v0, v0, 0x0002
8002BBD8  sh    v0, 13392(v1)
```

If a file called `DEBUG.TXT` is present in the root of the disc, bit 1 of a
global flag word is set. There is no `DEBUG.TXT` on this disc, and the check
costs one directory lookup at boot.

*Tales of Destiny* had exactly the same string and exactly the same idea. It is
the studio's standard switch: burn a scratch disc, drop a file in the root, get
the debug build's behaviour out of the retail binary.

What bit 1 of `0x800D3450` actually enables is not traced here. Seventy-nine
instructions in the executable carry the displacement `13392`, of which
thirty-five are `lhu` and seven are `sh` — so the flag word is read from
thirty-five places and written from seven. That is a lot of readers for one
boolean, which suggests the word packs several unrelated flags and bit 1 is
only one of them.

---

## 5. `SLPS-0304x`

The same routine formats two families of file name:

```
\SLPS_030.5%c;1    with '0', '1', '2'   ->  SLPS-03050 / 03051 / 03052
\SLPS_030.4%c;1    with '5', '6', '7'   ->  SLPS-03045 / 03046 / 03047
```

and accepts either as a valid disc of the set. This disc is `SLPS_030.50`.
Nothing else in the binary mentions the `0304x` set, no asset differs, and the
loop treats the two families as interchangeable — the same disc number comes
out either way.

So the build shipped ready to run from a second three-disc pressing under a
different catalogue block. Which pressing that was cannot be settled from disc
1 alone. [99](99-open-questions.md).

The user-facing half of the same machinery is in `DAT/N.BIN`:

```
DISC 3 に交換して下さい。          please change to disc 3
DISC 2 に交換して下さい。
DISC 1 に交換して下さい。
正しいディスクをセットしてください。 please insert the correct disc
ディスクを入れ直してください。       please re-insert the disc
```

---

## 6. Nine cutscenes that were cut

The resource table ([03](03-executable.md) §5) allocates seventeen consecutive
ids, 3400 to 3416, to movies:

```
OP  01  02  03  04  06  07  09  12  15  19  20  21  22  23  24  25
```

Thirteen of those are on discs 2 and 3, which is ordinary. What is not
ordinary is that the numbering runs to 25 and **05, 08, 10, 11, 13, 14, 16, 17
and 18 have no entry at all**. They were not lost in mastering — they never got
an id, so they were already gone when the resource table was generated.

Nine numbered cutscenes were planned into a twenty-five-slot sequence and did
not survive to the build.

---

## 7. Debug output in three shipped mini-games

The eight `SG/*.BIN` overlays are the mini-games, and three of them still carry
their `printf` format strings:

```
SG/TRAIN_1.BIN   spad clear %x
                 file_p %x
                 tr1 return code %d
                 p_disp %x
                 alloc_size %d

SG/SEA_WAR.BIN   ret code %d

SG/RAFTING.BIN   fade in            <- the very first bytes of the file
```

`tr1 return code` names the file (`TRAIN_1`), `alloc_size` and `file_p` are
allocator and file-handle traces, and `spad clear` is the scratchpad — the
PlayStation's 1 KB of fast RAM at `0x1F800000`. `SG/RAFTING.BIN` opens with the
literal string `fade in` at offset zero, before a single instruction.

Their neighbours are clean, so this is not a global debug build — it is three
overlays that were never given the final pass.

For completeness, the same overlays' *user-facing* strings survive too, in
English: `HI_SCORE`, `%dx10=%dpts.`, `CALL HELP`, `MAX CHAIN`, `%d [%dxSCORE]`
in `SEA_WAR.BIN`; `1P  HI-SCORE` and `1-2P  HI-SCORE` in `DANCE.BIN`.

---

## 8. Smaller things

**`DAT/AS.BIN`** is a 912-byte overlay whose first 60 bytes are three English
strings:

```
ADJUST SCREEN
EXIT : START BUTTON
DEFAULT : SELECT BUTTON
```

The screen-position adjustment screen, in English, in a Japanese-only release.

**`DAT/D.BIN` and `DAT/I.BIN`** are 4,208-byte twins that differ in 55 bytes.
Both are the playable-character parameter table — sixteen name fields:

```
リッド    ハーシェル      Reid Hershel
ファラ    エルステッド    Farah Oersted
キール    ツァイベル      Keele Zeibel
メルディ  レイス          Meredy Ras
チャット  フォッグ        Chat Fog
エッグベア ハーシェル     Egg Bear Hershel
キール    ツァイベル      (again)
メルディ  シゼル          (again)
```

Six party members and then the four debug forms from §1 — the bear carries
Reid's surname, and the duplicate Keele and Meredy entries are the child
versions.

`D.BIN` fills in what `I.BIN` leaves at zero: a run `01 02 03 … 16` at `+0x7A`,
another `19 1A … 29` at `+0x14A`, `6B 6C 6E 6F` at `+0x48C`, `61 62 63 64 65` at
`+0x55B`. Those are lists of granted abilities or items. `I.BIN`'s are all
zero, and three 16-bit stats differ — `1000` against `2000`, `200` against
`900`.

So `I` is the shipping new-game state and `D` is the developer's, and both are
on the disc. Which one is loaded when is not traced here, but the pairing with
`DEBUG.TXT` is hard to miss.

**Directory timestamps from 1994.** Every file in the ISO is dated
2000-10-02; every *directory* is dated **1994-06-06**, at five different times
between 22:42:32 and 22:48:50 GMT+9. That is six months before the PlayStation
launched in Japan. The *Tales of Destiny* disc, by contrast, stamps all four of
its directories with the real mastering moment. Whatever produced Eternia's
directory records read its dates from somewhere that had a 1994 clock.

**A silent CD-DA track.** `3.DA`, three minutes and two seconds, every byte
zero, referenced by nothing, and stamped 2000-06-14 — four months older than
anything else on the disc. [02](02-disc.md) §4.

**Mutsumi Inomata's name in the executable**, at `0x80098FC0`, three bytes
after the compiler's `__DATE__` stamp:

```
Ver. Oct 29 2000 16:14:40
◯いのまたむつみ
◯2000 NAMCO LTD., ALL RIGHTS RESERVED
```

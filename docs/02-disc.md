# 02 — The disc

Plain ISO 9660 Level 1 with the Sony CD-XA extension. Forty-eight files, five
directories, no path table tricks, no hidden extents. The interesting things
are all in the layout and in the sector modes.

Reports: [`iso-volume.txt`](../reports/iso-volume.txt),
[`disc-layout.txt`](../reports/disc-layout.txt),
[`sector-map.txt`](../reports/sector-map.txt).

---

## 1. The volume descriptors

Two descriptors, at LBA 16 and 17: a primary and a terminator. No supplementary
volume descriptor, so no Joliet, no long names.

```
system id       'PLAYSTATION'
volume id       'TALESOFETERNIA'
volume blocks   295991
block size      2048
publisher       'NAMCO LIMITED'
preparer        'NAMCO LIMITED'
application     'PLAYSTATION'
XA signature    b'CD-XA001'  at offset 0x400
created         '0000102916000000'
modified        '0000000000000000'
```

Two things in there are worth stopping on.

**`volume blocks` is 295,991 and the track is 282,333 sectors.** The volume
descriptor declares 13,658 more blocks than the data track physically has —
which is exactly the length of the CD-DA track. The mastering tool counted the
audio track into the ISO volume size, and `3.DA` (see §4) is the file that
describes it. Any tool that trusts `volume blocks` and reads sequentially will
run off the end of the data track.

**The creation timestamp has no year.** `0000102916000000` parses as
year 0000, month 10, day 29, hour 16 — and the executable's own build stamp is
`Ver. Oct 29 2000 16:14:40`. So the *month, day and hour are real* and the year
field was left at zero. The ISO 9660 directory records, meanwhile, are all
dated 2000-10-02, four weeks earlier, from `19:05` to `19:12` — the mtimes of
a staging directory that the master was built from. The one date that is
internally consistent with the code is Oct 29, and the disc records it with its
year blanked.

---

## 2. Layout

The order of the files on the disc is not the order of the directory, and it is
not alphabetical. It is a deliberate seek layout:

```
LBA      16   volume descriptors, path tables, root
         24   DAT/            small tables first, then B.D, then M.D
      12133   DAT/M.D         87,329 sectors — 31% of the disc in one run
      99549   FIELD/          overlays, then F.D
     113464   MOVIE/          four .STR
     169289   SG/             A.D, then eight sub-game overlays
     175714   XA/             E.XA, T.XA, V.XA — 106,080 sectors
     281794   SLPS_030.50     the executable
     282182   SYSTEM.CNF
     282183   150 sectors of post-gap
     282333   end of the data track
```

**The executable is the second-to-last file on the disc.** `SYSTEM.CNF` sits
after it, and both are past 200 MB of voice data at the outer edge. This is the
opposite of the usual arrangement, where boot files go first so the initial
load is a short seek from the lead-in. It is what an appended-at-master-time
build looks like: the game data was laid out once, and the executable was
dropped in at the end where re-mastering it does not move anything else. The
Oct 2 / Oct 29 date split says the same thing.

The four `.BIN` overlay groups sit immediately in front of the big archive they
belong to (`DAT/*.BIN` before `M.D`, `FIELD/*.BIN` before `F.D`,
`SG/*.BIN` after `A.D`), so loading a field or a sub-game is a short seek from
whatever the game was reading before.

---

## 3. Sector modes

The whole track is Mode 2. Form 1 carries the file system and program data;
Form 2 carries XA-ADPCM.

| Submode | Meaning | Sectors | Share |
|---|---|---:|---:|
| `08` | DATA | 120,223 | 42.6% |
| `64` | RT \| FORM2 \| AUDIO | 82,228 | 29.1% |
| `48` | RT \| DATA | 48,842 | 17.3% |
| `00` | — | 30,929 | 11.0% |
| `89` | EOF \| DATA \| EOR | 51 | 0.0% |
| `E4` | EOF \| RT \| FORM2 \| AUDIO | 50 | 0.0% |
| others | | 9 | 0.0% |

Form 1: 200,051 sectors. Form 2: 82,282, 29.1% of the track.

`48` — real-time Form 1 — is the video. **The MDEC bitstream in the `.STR`
files is carried in Form 1 sectors, not Form 2**, with the movie's own audio
interleaved as Form 2 XA on channel 1. That is the standard Sony arrangement
and it is why the video costs 2048 bytes of payload per sector rather than
2324.

`00` — no flags at all — is 11% of the disc and is not padding. Those 30,929
sectors are the *empty slots* of the XA interleave, and they are not blank.
See [10](10-leftovers.md); they are where the build machine's directory tree
turned up.

The XA attribute bits in the directory records decode as:

| Attribute | Meaning | Files |
|---|---|---|
| `0D55` | Mode 2 Form 1 | all 41 data files |
| `2555` | interleaved | the four `.STR` and the three `.XA` |
| `4555` | CD-DA | `3.DA` |

(The bit positions are 11 = Mode 2 Form 1, 12 = Mode 2 Form 2, 13 =
interleaved, 14 = CD-DA, 15 = directory. `tools/iso9660.py` in this repository
labels them that way; the same file inherited from an earlier pipeline had the
labels one bit low, which is why `3.DA` reads as `INTERLEAVED` there and
`CDDA` here.)

---

## 4. `3.DA`, the silent track

The root directory contains one file that no tool can read from the data track:

```
      282483    27,664,384  2000-06-14 12:54:40  3.DA;1   attr=4555[CDDA]
```

Its extent starts at LBA 282,483 — 150 sectors past the end of the 282,333-
sector data track, which is exactly the two-second pregap plus the start of
track 2. `3.DA` *is* the CD-DA track, given a name in the file system so the
volume size adds up.

It is **32,123,616 bytes of digital silence**. Every byte of track 2 is zero.
Three minutes and two seconds of nothing.

Nothing in the executable opens it — there is no `3.DA` string, and the only
`CdlPlay` in the binary is the PSY-Q command-name table, which is present in
every PSY-Q build whether the command is used or not. It has the oldest
timestamp on the disc by four months (2000-06-14, against 2000-10-02 for
everything else), which is what a placeholder that was created once and never
revisited looks like.

Why a silent audio track is there at all is open. The two ordinary reasons —
reserving the CD-DA area for a soundtrack that ended up as SEQ, or satisfying a
mastering template that always emits one audio track — are both consistent with
what is on the disc and neither is provable from it. The other two discs of the
set would settle it: if `3.DA` is silent there too, it is a template.

---

## 5. Slack

There is very little.

Exactly **178 sectors of the 282,333 are not inside any file's extent**, and
every one of them is accounted for:

| Run | Sectors | What |
|---|---:|---|
| 0 – 23 | 24 | system area, volume descriptors, path tables, root and `DAT` records |
| 99,548 | 1 | the `FIELD` directory's records |
| 113,463 | 1 | the `MOVIE` directory's records |
| 169,288 | 1 | the `SG` directory's records |
| 175,713 | 1 | the `XA` directory's records |
| 282,183 – 282,332 | 150 | post-gap, verified all-zero |

That is 0.063% of the track outside the files, against 0.07% on the *Tales of
Destiny* disc — the same mastering discipline three years on. The compression
is doing its job and there is no dead space between files at all.

The 63 MB inside the XA files is a different matter entirely, and it is not
slack — it is the interleave's shape. [10](10-leftovers.md).

# Myst (Europe (PAL)): notes

"Read" means read in the code or on the disc; nothing here was seen in a running game yet, unless it says so.

## Disc

- 1 track, no CD audio.
- Track 1: 658,997,472 bytes, MD5 0b2076c28aef258bea37a04a24e06fd6, SHA-1 921e4e36ddea48c3eb20c2e2354f5d4014ca3a50, CRC-32 1c9f467b.
- Serial SLES-00218, volume MYST. Program SLES_002.18: load 0x80010000, entry 0x80028128, size 0x6A000.

## Code (read on the disc)

- One program. `scan_code.py`: of 20 data files, only SLES_002.18 holds code (1161 `jr ra`). MYSTIS, CHANNEL, SELEN, MECHAN, STONE, DUNNY and LANG.OUT are script bytecode (magic `EDOC`), one per Age; the program says "ViSOS v0.3, Visual Sciences". So no overlays and no `aot/overlays.json`.
- The program starts its first script from its own command line `/c65280 /i9000 lang.out /pal`. No `lui 0xBFC7/0xBFC8`: it does not read the BIOS region letter.
- No CD audio. Films: INTRO, LOGOS, CREDITS.STR (Form 2, XA sound). Game sound is inside `!SMN` streams (Form 1) and goes through the SPU.
- Mouse: the scripts have EnableMouse, GetMouseX, GetMouseY. psxrecomp emulates the PlayStation Mouse; `game.toml [controller] special_devices = ["mouse"]` offers it.
- Saves: memory card names BESLES-00218 (the program also holds BASCUS-94602), slots bu00: and bu10:.
- Copy protection: none seen; a 1996 disc, older than LibCrypt (1998). No `.sbi` asked for.
- Black screen at start with OpenBIOS, seen and fixed: before allocating its picture buffer the game calls `memset(NULL, 0, 0x85E00)`
  (BIOS A0:2B, at 0x80037F48). The Sony BIOS refuses a NULL address; OpenBIOS filled from address 0 and wiped the exception vector.
  psxrecomp now refuses it too (OpenBIOS only).
- Languages: chosen at the start (lang.out); French, German, Italian and Spanish texts in four `.txt` files, English in the program.

## In the running game

- The card on screen is the number at 0x80070618: 9000 language menu, 9002 the Myst linking book, 8336 first view of the dock,
  8079 the path where Atrus's note lies, 25971 the note held open. The numbers are the original HyperCard ones.
- The pointer is at 0x80070C34 (x) and 0x80070C36 (y), in the game's 544x332 view; the picture shown is 640x480.
- Select opens the options book (Load Game, Save Game, transitions, sounds); Start pauses. A save asks for a block, then a name.
- A new view appears strip by strip while it is read from the disc; `tools/run/route.py` waits for the picture to stand still.
- The opening film is quiet on purpose: the game sets the sound chip's CD input to 12544 of 32768 (effective volume, reverb off),
  -8.34 dB. Measured on the Mac mini: the port's output matches the disc's own sound track of INTRO.STR at -8.3 dB (fit 1.00 over 51 s).
- Load and save screens: two memory cards, left (`card1.mcd`) and right (`card2.mcd`). The game first writes "No Memory Card" on
  both, then draws the free blocks over the text; on the left some letters stay visible between the blocks. PCSX-Redux does the same
  with the same disc, so it is the game's own drawing. A game saved on either card loads after a restart (measured on the
  Mac mini).
- Save Game is crossed out on the first linking book (also in PCSX-Redux).
- 30 minutes on the Mac mini M4 (commit 532938e, silent SDL sound device, 2026-12-27): 49.75 pictures a second, 10 loads of 409 to 414
  pictures of the game (the first one, from the linking book, 516), 0 untranslated calls, 0 underruns. Sound given to the device:
  82,304,000 samples (1,866 s of a run of about 1,990 s); 4,870,286 dropped as overflow, the silent device reading a little slowly.
  The game's memory went up to 682 MB; a kit's generate and rebuild up to 701 MB (MacBook M1).
- HD Views on and off, the public 0.3.0 macOS kit, a new player's settings, Mac mini M4, `tools/run/speed.py`, 2026-12-28: opening,
  linking book, dock, library front, turning, library and a journal page, 15 s each, pointer at rest and moving. 49.9 to 50.0
  pictures a second both ways (engine of 0.3.0: 49.99 fields a second, as the console), 8.6 to 9.1 ms of processor a picture both
  ways, under 300 interpreted instructions a picture, no sound gap (`bridge-pull`, the silent device read 0.95 of the run with HD, 0.93
  without). Memory up to 296 MB with HD Views, 186 MB without. Not measured: a long session, the Ages, a MacBook M1.
- Update 0.3.0 to 0.4.0 (commit 071b391, the macOS kit built on a Mac mini, tried on an Apple M6 Mac, 2026-12-28): the kit
  unzipped over a 0.3.0 install that had been moved to another folder. Generate & rebuild took 202 s, no interpreted warning.
  Saves, settings, mods and the HD views (2016 of 2016) unchanged; the 0.3.0 card save and save state slot 1 load. The rebuilt
  program has the same code size, symbol names and code generator hash as a fresh set-up of the same zip.
- 30 minutes with HD Views on, 0.4.0 (kit of commit 071b391 rebuilt over the public 0.3.0 install, Mac mini M4, a new player's
  settings, compile cache emptied, 2026-12-28): 32.8 minutes, 11 loads, 49.99 pictures a second, no sound gap, 0 untranslated
  calls, no HD view missed or failed. Silent stand-in device: it read 0.93 of the run and the rest was dropped as overflow, so it
  could hide a gap. Again for 8.8 minutes on the real device at volume 0 (`SOUND=real` in `tools/run/run.sh`): 49.98 pictures a
  second, the device read 1.000 of the run, `bridge-pull`, no gap, no overflow drop.
- Update 0.4.0 to 0.5.0 (commit 1315728, the macOS kit built on a Mac mini, tried on an Apple M6 Mac, 2026-12-28): the kit
  unzipped over the 0.4.0 install. Generate & rebuild took 116 s, no interpreted warning. Saves, settings, mods and the HD views
  (2016 of 2016) unchanged; the 0.3.0 save state slot 1 loads. Same code size, symbol names and code generator hash as a fresh
  set-up of the same zip. PLAY clicked in the launcher: 50.00 pictures a second, HD Views on.
- 30 minutes with HD Views on, that install, a new player's settings, compile cache emptied, real sound device at volume 0
  (Apple M6, 2026-12-28): 31.7 minutes, 11 loads, 49.99 pictures a second, the device read 1.000 of the run, `bridge-pull`, no
  gap, no overflow drop, 0 untranslated calls, no HD view missed or failed.
- Stoneship, that install (`tools/run/age.py save` then `load`, English, 2026-12-28): 35 looks at 27 views, 99.0 % of their dots
  in HD, no view missed or failed, no sound gap, 0 untranslated calls; Save Game in the Age, then its load after a restart.
- `tools/run/ages.py all` (`tools/run/edoc.py` reads the clicks from the game's own scripts) plays Stoneship to its end, then
  the island's puzzles up to the first view of Mechanical, Selenitic and Channelwood. Two waits matter: Stoneship's generator
  runs for under 7 minutes, and in Channelwood the match burns 30 s and the tree sinks while the pointer moves.
- A freeze in Stoneship (2026-12-29, Apple M6). The ambient sound under the ship is streamed into two halves of the SPU's
  memory, and one of its sectors (disc sector 160941) holds a stray Loop Start block. The game writes the voice's repeat address
  while it plays; the engine let the block move it anyway, the voice then looped on a part of one half, the SPU interrupt never
  came again, and the next sound effect the game waits for (the panel that opens) held it for ever. A walk from the generator to
  that panel froze 2 times in 3 to 5; with the written address kept (psxrecomp `5365ff4f`), 0 in 8.
- Update 0.5.0 to 0.6.0 (commit 5e05d3e, the macOS kit built on a Mac mini, tried on an Apple M6 Mac, 2026-12-29): over a fresh set-up of
  the 0.5.0 zip, whose program has none of the new code, with its saves and HD views. Generate & rebuild 83 s, no interpreted
  warning; 2044 user files unchanged; the states made with 0.5.0 and 0.3.0 and the card save load; PLAY in the launcher 50.10
  pictures a second, HD Views on; a state made after the update shows 99.9 % of the view in HD at its load (0.3 % for an older one).
- Long run (2026-12-29, Apple M6, the 0.6.0 install above, the computer's sound device at volume 0, `tools/run/ages.py all 3`):
  Stoneship from the arrival to the way back, then the three Ages: 22.2 minutes, 49.98 pictures a second, 0 sound gaps, 98.3 % of
  231 looks' dots in HD at 161 views, none missed or failed, 0 untranslated calls. The same run beside other jobs had 3 sound gaps.
- Update 0.6.0 to 0.7.0 (commit 9eddc9ff, the macOS kit built on a Mac, tried on an Apple M6 Mac, 2026-12-29): over the 0.6.0
  install. Generate & rebuild, with the 2,743 animation pictures made after it, 215 s (the pictures alone 2 min 20 s, 85 MB), no
  interpreted warning; saves, settings, mods and the 2016 views unchanged (2041 files); PLAY 50.00 pictures a second.
- Long run (2026-12-29, Apple M6, that install, a new player's settings, sound device at volume 0, `tools/run/ages.py all` from
  the boot): 39.6 minutes, 49.99 pictures a second, 0 sound gaps, 0 untranslated calls, 98.5 % of 355 looks' dots in HD at 261
  views, none missed; 308 animation frames decoded by the game, 681 HD pictures loaded, none failed. Animations seen in HD on
  Channelwood's lift window and on the book back to Myst, each compared with the disc's own frame.
- Dithering (2026-12-29): `[video] dithering` stays on its default. Four views with HD Views on (the island, the lighthouse,
  Selenitic, Channelwood) give the same picture, on every sampled dot, in the three modes: the views are copied to the screen, not
  drawn with the console's dithered polygons.
- On the save and load screens the pointer can stop 8 units off the point a script asks for, outside the block: `slot()` in
  `tools/run/route.py` clicks until the box opens.
- The four other languages (2026-12-27, engines da4b3d6a and 64014b5e, Mac mini M4, script `tools/run/languages.py`): in French, German, Spanish
  and Italian the note held open, the options book and the save and load screens are in that language; a game saved on the right
  card loads after a restart; 0 untranslated calls, 0 underruns. Not tried: the books, the films' sound and the other Ages in them.
- Views are not textures: each one is sent to the screen as 24-bit pixels copied into video memory (no drawing command at all),
  and the dissolve between two views reads the screen back. The HD texture packs of the engine cannot replace them.
- After "Yes" on a load, the card number changes a few seconds before the load screen goes away: a script waits on the picture, not
  on the number (`load()` in `tools/run/route.py`).
- Views with flying birds: the game shows a 24-bit still, then decodes small strips of it. psxrecomp blacked out the rest of the still
  as if it were an old movie frame; fixed in the engine (f34462d4). Measured on the dock: whole about 6 s after the view changes, as in
  PCSX-Redux.

## Pictures on the disc (for HD, version 0.2.0)

- `MYSTG.PAK` with `MYSTG.IDX` (3593 entries of offset, size, hash): 2905 `!RMN` stills (544x333, stored 544x336: whole 16x16 blocks, own packing), 548 `!SMN` streams (479 MB, animations with sound), 3 `RW24` raw 24-bit pictures (640x256), 1 picture of 64x64, 136 small tables.
- Outside it: `LEGAL.RAW` (RW24, 640x200), three `.STR` films, the font `MYSTFONT.SPR` (`SRLE`). No TIM picture found in the program or the scripts.

## HD views (for 0.3.0)

- A `!RMN` still is: magic, width, height, coded width, coded height, then a compressed frame like Sony's BS format, macroblocks column
  by column. The game's own unpacker (function 0x8003F21C of SLES_002.18, its table built by 0x8003EF40) is not the textbook one: it
  drops some codes and nudges the quant scale. `tools/assets/still_tool.c` therefore runs those two functions in a small MIPS I
  interpreter, from the SLES_002.18 of the player's disc: nothing of the program is in the repository or in the kit. The picture maths
  after that are the engine's. 20 full views decoded so were equal, byte for byte, to what the running game had in video memory
  (the only dots that differed were under the pointer, gulls and a moving book).
- The pack (`tools/assets/myst_hdviews.py`): every full view of the disc through Scale2x, then Real-ESRGAN, four times larger, JPEG.
  The framework (`gpu_still_hd`) knows a view by the words the game sends to the MDEC, and compares each dot on screen with the
  view's own: a dot still equal to it shows the HD block, a dot of the pointer, of a dissolve or of an animation is drawn as without
  the pack. So a pack holds no original picture, and nothing moves or changes in the game.
- A full view is 544 or 543 dots wide. The two 543 ones (entries 1386 and 1387) are Atrus's note to Catherine in Italian, over two
  backgrounds: they are stored and decoded as 544 x 336 like every view. A tool that keeps only 544 leaves them out; the engine's
  `missed_pictures` then counts 1 on the note (2026-12-27). The pack has 2016 views.
- A save state restores video memory without the words that were sent to the MDEC, and the MDEC keeps neither input nor output
  after a decode. Since 0.6.0 a state made with HD Views holds the newest picture (its key and original dots, section `STHD`,
  about 0.3 MB more: 1.38 MB against 1.11 for the same view): measured 2026-12-28 on an Apple M6, a view is 99.9 % in HD right after its state is loaded (0.3 % before).
  A state made with 0.5.0 or older still loads, without the picture until the next view.

- Since 0.7.0 the pack also holds the frames of the small animations. They are in `!SMN` streams of MYSTG.PAK (548 streams, 132
  with pictures, 54,436 frames; all decoded 2026-12-29), one `!RMN` frame every few sectors. Streams of 200 frames or fewer are the
  things that move inside a view (62 streams, 4,087 frames, 2,743 different ones); longer ones are films and stay as they are.
  The pack does not say where a frame goes: the engine finds it on the screen by its own dots and lays it over the view.

## Existing work

Searched 2026-12-26 (web, GitHub): no port, recompilation or decompilation of the PlayStation version. ScummVM plays only the Windows versions (another data format); nothing from it is used. `niemasd/GameDB-PSX` lists the disc's files.
What this port brings: (1) the PlayStation game, all five languages, as a native program on macOS, Windows and Linux; (2) the player's own mouse as a PlayStation Mouse; (3) no console, no emulator setup: the player's disc image is enough; (4) later, sharper stills and films made on the player's computer; (5) the disc's formats written down for the next person.

## Commands

Heavy jobs go one at a time through `tools/heavy_lock.sh`. Debug port 4378. The disc is read from `ISO/`, which git ignores.
Start one only if the one before ended with 0.

```bash
tools/heavy_lock.sh myst-gen tools/run/generate.sh
tools/heavy_lock.sh myst-build tools/run/build.sh
tools/heavy_lock.sh myst-first tools/run/run.sh build-release tools/run/first_run.py
```

The routes of `tools/run/route.py` wait on the card number in memory, so they do not depend on the machine's speed: `save` (the island,
Atrus's note, a save), `load` (the same save after a restart), `switch`, `intro` (the opening, with its sound recorded), `explore` and
`soak` (30 minutes). `load`, `explore` and `soak` need the card that `save` wrote.

`tools/run/age.py` goes from the boot to Stoneship, the first Age beyond the island, and counts the HD part of its views: the snake,
insect and leaf pillars by the fountain raise the ship at the dock, and the linking book is in its cabin. `save` walks
to the telescope and saves there; `load` starts the game again, loads that save and walks on (both need the same memory cards). `tools/run/visit.py` keeps the game open and walks it order by order, to find a new way.

```bash
tools/heavy_lock.sh myst-route tools/run/run.sh build-release tools/run/route.py save
```

The macOS kit, made and set up as a player gets it, is `tools/run/kit.sh` (`compile`, `pack`, `setup`).
`tools/make_icon.py` draws the icon.

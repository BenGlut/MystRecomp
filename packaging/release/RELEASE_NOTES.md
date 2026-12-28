Myst for the PlayStation (Europe (PAL), SLES-00218), running as a native program.

**Updating from 0.2.0, 0.3.0 or 0.4.0:** close the game, unzip over the same folder and replace the files, then open the game: the
window names the version it found. Click **Generate & rebuild…** again. It compiles the whole game again, a few minutes; your
saves, settings, mods and HD views stay.

New in 0.5.0:

- The framework shared with the other ports is newer. Nothing is meant to change in play.

**HD Views (from your disc)**, in the launcher's **Mods**, stays off by default: every full view of the disc made four times
larger on your computer, once. It needs OpenGL and a graphics card with Metal or Vulkan, 0.6 GB of disk, and from 14 minutes
(Apple M6) to 38 minutes (MacBook M1). Animations and films keep their original definition. After a save state is loaded, the view
keeps the disc's definition until you move.

**Tested** with the macOS kit on an Apple M6 Mac, by a script; no person played it:

- unzipped over a 0.4.0 installation: the game rebuilt in 2 minutes, saves, settings, mods and HD views stayed, a save state made
  with 0.3.0 loads, and **PLAY** in the launcher starts the game at 50 pictures a second with HD Views;
- in Stoneship, the first Age beyond the island (English): a walk, **Save Game** there, a restart, that save loaded and the walk
  gone on. 27 different views, none missing from the HD views;
- 30 minutes of play on the island with HD Views on, at 50 pictures a second, on the Mac's own sound output, volume at zero,
  without a sound gap.

**Not tested:** play on Windows and Linux (those kits are built and checked, not played), a controller or a mouse, the other pressing
of the disc, an update from 0.2.0, the puzzles of the Ages and the way back to Myst, the Ages in the four other languages.

- You build it from your own disc image (.cue and .bin). No game data is included.
- No BIOS file to find: the free OpenBIOS is built in.
- Five languages in the first menu.
- Keyboard, controller or the computer's mouse as a PlayStation Mouse.

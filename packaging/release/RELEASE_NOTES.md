Myst for the PlayStation (Europe (PAL), SLES-00218), running as a native program.

**Updating from 0.2.0 or 0.3.0:** close the game, unzip over the same folder and replace the files, then open the game: the window
names the version it found. Click **Generate & rebuild…** again. It now compiles the whole game again, a few minutes; your saves,
settings, mods and HD views stay.

New in 0.4.0:

- **An update always rebuilds the whole game.** Before, over a game that had been installed after the new kit was made, the old
  program could stay although the window said it was done.
- Another pressing of the European disc with the same game program is accepted.
- The framework shared with the other ports is newer: a repair of a short sound gap that could happen the first time a part of a
  game was played on a Mac (never seen in Myst), and of two text functions of the free BIOS.

**HD Views (from your disc)**, in the launcher's **Mods**, stays off by default: every full view of the disc made four times
larger on your computer, once. It needs OpenGL and a graphics card with Metal or Vulkan, 0.6 GB of disk, and from 14 minutes
(Apple M6) to 38 minutes (MacBook M1). Animations and films keep their original definition. After a save state is loaded, the view
keeps the disc's definition until you move.

**Tested** with the macOS kit on Apple silicon, by a script; no person played it:

- unzipped over a 0.3.0 installation that had been moved to another folder (Apple M6): the game rebuilt in 3½ minutes, saves,
  settings, mods and HD views stayed, and a 0.3.0 card save and save state load;
- with HD Views on, after the same update (Mac mini M4): 30 minutes at 50 pictures a second without a sound gap on a stand-in sound
  device, then 9 minutes more on the Mac's own sound output, volume at zero, without one.

**Not tested:** play on Windows and Linux (those kits are built and checked, not played), a controller or a mouse, the other pressing
of the disc, an update from 0.2.0.

- You build it from your own disc image (.cue and .bin). No game data is included.
- No BIOS file to find: the free OpenBIOS is built in.
- Five languages in the first menu.
- Keyboard, controller or the computer's mouse as a PlayStation Mouse.

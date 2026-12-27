Myst for the PlayStation (Europe (PAL), SLES-00218), running as a native program.

**Updating from 0.2.0:** close the game, unzip over the same folder and replace the files, then open the game: the window names
the version it found. Click **Generate & rebuild…** again; your saves, settings and mods stay. If you moved or renamed the folder
after the installation, unzip into a new one, then copy your memory cards from the old folder.

New in 0.3.0: **HD Views (from your disc)**, in the launcher's **Mods**, off by default. Every full view of the disc is made
four times larger on your computer, from your own disc, once: turn it on, press **Play**, wait for the progress bar. It needs
OpenGL and a graphics card with Metal or Vulkan; Real-ESRGAN is downloaded once (about 50 MB). The
views take 0.6 GB of disk; making them took 38 minutes on a MacBook (M1) and about 14 minutes on an M6. Moving pictures (animations,
films) keep their original definition, and look softer than the view around them. Painted-looking conifers and slightly wavy
book spines are the AI's doing.

**Tested** with the macOS kit on an Apple M6 Mac, by a script; no person played it:

- set up from the disc, then updated over a 0.2.0 folder: saves and settings unchanged, the 0.2.0 card save and save state load;
- HD Views made by the kit from the disc (2016 views, 554 MB, about 14 minutes), then Play, load, save, quit, a second start and load;
- the views counted in the running game in English, French, German, Italian and Spanish (`docs/hd-coverage.json`): 99 % of the
  island, the note and a journal drawn in HD, Atrus's note seen in HD in all five.

**Not tested:** the download of Real-ESRGAN by this kit (the program was already on that Mac; the download command and its check
are those of Rayman's kit, where it ran with 0.2.1); speed, memory and sound with HD Views on; the Ages beyond the island; play on
Windows and Linux (both kits are built, and the Windows setup window starts on a test machine).

- You build it from your own disc image (.cue and .bin). No game data is included.
- No BIOS file to find: the free OpenBIOS is built in.
- Five languages in the first menu.
- Keyboard, controller or the computer's mouse as a PlayStation Mouse.


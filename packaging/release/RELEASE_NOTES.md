Myst for the PlayStation (Europe (PAL), SLES-00218), running as a native program.

**Updating from 0.2.0 or later:** close the game, unzip over the same folder and replace the files, then open the game: the
window names the version it found. Click **Generate & rebuild…** again. It compiles the whole game again, a few minutes; your
saves, settings, mods and HD views stay.

New in 0.6.0:

- **Repaired: a freeze in Stoneship.** Under the ship, the ambient sound could get stuck on a short loop, and the game then stood
  still for ever on the next sound it waited for. 0.1.0 to 0.5.0 have it.
- **HD Views** are there as soon as a save state is loaded. A state made with 0.5.0 or older still loads; its view turns HD when
  you move.
- A script now finishes **Stoneship**, the first Age beyond the island, and reaches **Mechanical**, **Selenitic** and
  **Channelwood**.

**HD Views (from your disc)**, in the launcher's **Mods**, stays off by default: every full view of the disc made four times
larger on your computer, once. It needs OpenGL and a graphics card with Metal or Vulkan, 0.6 GB of disk, and from 14 minutes
(Apple M6) to 38 minutes (MacBook M1). Animations and films keep their original definition.

**Tested** with the macOS kit on an Apple M6 Mac, by a script; no person played it:

- unzipped over a 0.5.0 installation: the game rebuilt in 83 seconds; saves, settings, mods and HD views stayed; save states
  made with 0.5.0 and 0.3.0 load, and the card save; **PLAY** in the launcher starts the game at 50 pictures a second with HD Views;
- **HD Views** right after loading a save state made with 0.6.0: 99.9 % of the view in HD, against 0.3 % before;
- all of Stoneship and the way back to the island, then the arrival in Mechanical, Selenitic and Channelwood (English);
- 22 minutes of that play with the computer's sound device (volume at 0): 49.98 pictures a second, no sound gap, no HD view missed.

**Not tested:** play on Windows and Linux (those kits are built and checked, not played), a controller or a mouse, the other pressing
of the disc, an update from 0.2.0, the puzzles inside Mechanical, Selenitic and Channelwood, the end of the game, the Ages in the
four other languages.

- You build it from your own disc image (.cue and .bin). No game data is included.
- No BIOS file to find: the free OpenBIOS is built in.
- Five languages in the first menu.
- Keyboard, controller or the computer's mouse as a PlayStation Mouse.

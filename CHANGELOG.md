# Changelog

Newest first. Versions follow `0.MINOR.PATCH`: MINOR for something new for the player, PATCH for corrections only.

## 0.7.0 - the small animations in HD too

- **Updating:** click **Generate & rebuild** again; it compiles the whole game again. Saves, settings, mods and HD views stay.
- Framework: `c0a9650d` of the branch shared with the other ports, plus the drawing of HD views, the picture kept in a save
  state and the sound repair (`a3da207b`).
- HD Views: the small moving things inside a view (a door, a lever, water, gears) are in HD too. The first **PLAY** after the
  update makes their 2,743 pictures from your disc, for a few minutes; the views already made are kept. Films stay as they are.
- A script solved Channelwood's water and came back to the island through its linking book.

## 0.6.0 - no more freeze under the ship in Stoneship, HD at once after a loaded state

- **Updating:** click **Generate & rebuild** again; it compiles the whole game again. Saves, settings, mods and HD views stay.
- Repaired: the game could freeze under the ship in Stoneship. The ambient sound got stuck on a short loop, and the next sound
  the game had to wait for never came. Every earlier version had it.
- HD Views: a view is in HD as soon as its save state is loaded. Before, it kept the disc's definition until you moved. A state
  made with 0.6.0 holds the picture; an older state still loads, without it.
- A script solved all of Stoneship and came back to the island, then solved what the island asks before each of three other Ages
  (Mechanical, Selenitic, Channelwood) and arrived in each. Their own puzzles are not tried.
- Framework: `042dc5e4` of the branch shared with the other ports, plus the drawing of HD views, the picture kept in a save
  state and the sound repair (`5365ff4f`).

## 0.5.0 - newer common engine

- **Updating:** click **Generate & rebuild** again; it compiles the whole game again. Saves, settings, mods and HD views stay.
- Framework: `042dc5e4` of the branch shared with the other ports, plus the drawing of HD views (`8a0ba520`). A save state made with 0.3.0
  still loads.
- A script went further in Stoneship, the first Age beyond the island: 27 different views, a Save Game there and its load after a
  restart, 99.0 % of the dots of those views in HD. None of the Age's puzzles is solved yet.

## 0.4.0 - an update always rebuilds the whole game

- **Updating:** Generate & rebuild now compiles everything again. Before, over a game that had been installed after the new kit
  was made, the old program could stay although the window said it was done.
- An update also works in a folder that was moved or renamed after the installation.
- Another pressing of the European disc with the same game program is accepted by the setup window.
- Framework: `63ee6e9c` of the branch shared with the other ports, plus the drawing of HD views (`4e098b8d`). It also brings a
  repair of a short sound gap that could happen the first time a part of a game was played on a Mac (never seen in Myst), and of
  two text functions of the free BIOS. A save state made with 0.3.0 still loads.
- Measured with HD Views on and off: speed, memory and sound (`NOTES.md`). A script reached Stoneship, the first Age beyond the
  island.

## 0.3.0 - HD views from your disc

- New in **Mods**: "HD Views (from your disc)", off by default. Every full view of the disc, four times larger, made once on your
  computer from your own disc: a clean-up of the edges, then Real-ESRGAN (downloaded once, about 50 MB). No artwork is in the
  kit. It needs OpenGL and a graphics card with Metal or Vulkan. The 2016 views took about 38 minutes on a MacBook (M1), about 14 on an M6, and 0.6 GB.
- Moving pictures (the animations and the films) keep their original definition. Where an animation plays over a view, its
  rectangle looks softer than the view around it.
- The AI does not know the artwork: conifers can look painted, and the spines of books a little wavy.
- The player's program is built without the engine's diagnostic recorders (0.1.0 and 0.2.0 had them on).
- A kit unzipped over an older folder asks you to run **Generate & rebuild**, instead of starting the old game without a word.
- Framework: `95c5969d` of the branch shared with the other ports, plus the drawing of HD views (`75dd6099`). It also lets a
  kit with more than 4000 files under `mods` start.

## 0.2.0 - the four other languages tried

- French, German, Spanish and Italian were tried: Atrus's note, the options book and the save and load screens are in the chosen
  language, and a game saved in one of them loads after a restart. The books and the other Ages were not tried in them.
- The game is now built on the framework branch shared with the other ports (psxrecomp `64014b5e`). Nothing else changes in play.
- A save and a save state made with 0.1.0 still load (tried on macOS).

## 0.1.0 - first version

- The European (PAL) disc SLES-00218, built from your own disc image, with its five languages in the first menu.
- Its own icon.
- Nothing is recorded unless you turn it on in Mods ("Playable Replays" is off).
- The free OpenBIOS is built in. The game started on a black screen with it; the engine now refuses the same empty-address
  writes as the console's BIOS does.
- Views of the island lost their lower half while birds flew over them; they stay whole now (engine).
- The computer's mouse can stand in for a PlayStation Mouse (chosen in the launcher; not tried yet).
- The HD textures switch is hidden: this game has no HD textures yet.

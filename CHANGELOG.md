# Changelog

Newest first. Versions follow `0.MINOR.PATCH`: MINOR for something new for the player, PATCH for corrections only.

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

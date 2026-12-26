# Myst (Europe (PAL)): notes

"Read" means read in the code or on the disc; nothing here was seen in a running game yet, unless it says so.

## Disc

- 1 track, no CD audio.
- Track 1: 658,997,472 bytes, MD5 0b2076c28aef258bea37a04a24e06fd6, SHA-1 921e4e36ddea48c3eb20c2e2354f5d4014ca3a50, CRC-32 1c9f467b.
- Serial SLES-00218, volume MYST. Program SLES_002.18: load 0x80010000, entry 0x80028128, size 0x6A000.

## Code

To be studied: other code files (`tools/study/scan_code.py`), overlays and their load addresses, frame step, pads.

- Overlays known ahead go in `aot/overlays.json` (psxrecomp docs/AOT_SHARDING.md); the build takes it when it is there.
- When one loads below 0x8007A000, the end of the program, `[runtime] overlay_region_floor` in `game.toml` has to be lowered to its address.

## Commands

Heavy jobs go one at a time through `tools/heavy_lock.sh`. Debug port 4378. The disc is read from `ISO/`, which git ignores.
Start one only if the one before ended with 0.

```bash
tools/heavy_lock.sh myst-gen tools/run/generate.sh
tools/heavy_lock.sh myst-build tools/run/build.sh
tools/heavy_lock.sh myst-first tools/run/run.sh build-release tools/run/first_run.py
```

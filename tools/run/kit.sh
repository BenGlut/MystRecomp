#!/bin/bash
# kit.sh <disc.cue>: the macOS kit of this clone made with the steps of .github/workflows/setup-kit.yml, unzipped in work/player and set up
# from that disc with the two commands a player's "Generate & rebuild" runs. The setup window itself is not clicked. Then the program
# to test is work/player/build-release/Myst, with the test scripts copied beside it: work/player/tools/run/run.sh build-release ...
# Run in a clean clone with its submodules, no generated/, and the SDL3 source already fetched:
#   psxrecomp/tools/ci/prefetch_sdl3.sh --out-dir .cache/sdl3-src
# Heavy: start it with tools/heavy_lock.sh myst-kit tools/run/kit.sh <disc.cue>
set -euo pipefail
CUE="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
source "$(dirname "$0")/env.sh"
BASH4="$(command -v /opt/homebrew/bin/bash || command -v bash)"
[ -d .cache/sdl3-src ] || { echo "no SDL3 source: see the top of this file"; exit 1; }
export MACOSX_DEPLOYMENT_TARGET=13.0
step() { echo "== $(date +%H:%M:%S) $1"; }
step "emitters";   bash psxrecomp/tools/ci/build_emitters.sh --framework psxrecomp --build-dir build-recompiler > logs/kit-emitters.log 2>&1
step "setup host"; { cmake -S . -B build-ci -G Ninja -DCMAKE_BUILD_TYPE=Release -DPSX_SETUP_WIZARD=ON -DPSXRECOMP_FORCE_SETUP_HOST=ON \
  -DPSX_SDL_BACKEND=SDL3 -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 -DCMAKE_DISABLE_FIND_PACKAGE_SDL3=ON -DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=ON \
  -DCMAKE_DISABLE_FIND_PACKAGE_Freetype=ON -DFETCHCONTENT_SOURCE_DIR_SDL3="$W/.cache/sdl3-src" -DPython3_EXECUTABLE="$PY" \
  && cmake --build build-ci; } > logs/kit-host.log 2>&1
grep -q "setup host (no game C" logs/kit-host.log
step "package";    rm -rf dist; SKIP_BUILD=1 "$BASH4" scripts/package_setup_kit.sh macos-arm64 > logs/kit-package.log 2>&1
Z="$(ls dist/*.zip)"; ls -l "$Z"
step "audit"
unzip -Z1 "$Z" > logs/kit-files.txt
if grep -E -i '^generated/|\.(cue|iso|chd|bin|sbi|str|xa|pak|raw|mcd|mcr)$|(^|/)(CHANNEL\.OUT|SLES_002\.18)$|^saves/' logs/kit-files.txt | grep -v '^bios/openbios\.bin$'; then
  echo "the kit holds disc-derived or per-user files"; exit 1; fi
grep -q '^Myst$' logs/kit-files.txt; grep -q '^bios/openbios.bin$' logs/kit-files.txt
step "unzip";      rm -rf work/player; mkdir -p work/player; unzip -q "$Z" -d work/player
P="$W/work/player"; mkdir -p "$P/tools" "$P/ISO" "$P/logs"; cp -R tools/run "$P/tools/"; ln -s "$CUE" "$P/ISO/"; ln -s "${CUE%.cue}.bin" "$P/ISO/"
cd "$P"
step "generate";   "$PY" psxrecomp/psxrecomp_cli.py generate --config game.toml --project-root . --disc "$CUE" > logs/kit-generate.log 2>&1 || { tail -30 logs/kit-generate.log; exit 1; }
step "rebuild";    "$PY" psxrecomp/psxrecomp_cli.py rebuild --config game.toml --project-root . --build-dir build-release --exe-basename Myst > logs/kit-rebuild.log 2>&1 || { tail -30 logs/kit-rebuild.log; exit 1; }
ls -l build-release/Myst; step "KIT done"

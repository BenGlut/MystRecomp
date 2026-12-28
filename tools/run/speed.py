#!/usr/bin/env python3
"""speed.py [seconds]: the game's pace on each kind of scene, `seconds` (15) each, as played: pictures a second (50 asked, the European
disc), processor time for a picture, instructions the interpreter ran for a picture, sound gaps, memory. Every scene with the pointer at rest and then on the move (with HD Views a
moving pointer has the picture put together again each time). Run it with HD Views and with PSX_STILL_HD_DIR=0, through run.sh with
NEW_PLAYER=1 (a new player's picture settings), alone on the computer:
NEW_PLAYER=1 tools/run/run.sh build-release tools/run/speed.py"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route import *

SECONDS = float(sys.argv[1]) if len(sys.argv) > 1 else 15
ROWS = []

def pid(): return subprocess.run(['lsof', '-t', '-iTCP:4378', '-sTCP:LISTEN'], capture_output=True, text=True).stdout.split()[0]
def ps(field): return subprocess.run(['ps', '-o', f'{field}=', '-p', pid()], capture_output=True, text=True).stdout.strip()
def cpu():
    t = 0.0
    for part in ps('cputime').split(':'): t = t * 60 + float(part)
    return t

def interpreted(): return call('dirty_ram_stats').get('insns_run', 0)

def nothing(k): time.sleep(0.25)
def sweep(k):                                      # the pointer left and right, a second each way
    put(1, 'LEFT' if k % 8 < 4 else 'RIGHT'); time.sleep(0.25)
def turn(k):                                       # a quarter turn every two seconds: a new view and its dissolve
    if k % 8 == 0: press('CROSS')
    else: time.sleep(0.25)

def measure(name, act=nothing):
    f0, c0, g0, i0, t0 = frame(), cpu(), underruns(), interpreted(), time.time(); k = 0
    while time.time() - t0 < SECONDS: act(k); k += 1
    f1, c1, g1, i1, t1 = frame(), cpu(), underruns(), interpreted(), time.time(); put(1)
    hd = call('still_hd')
    row = (name, (f1 - f0) / (t1 - t0), 1000 * (c1 - c0) / max(1, f1 - f0), g1 - g0, int(ps('rss')) // 1024, hd.get('enabled', 0), (i1 - i0) // max(1, f1 - f0))
    ROWS.append(row); say(f'{name}: {row[1]:.1f} pictures a second, {row[2]:.1f} ms of processor each, {row[3]} sound gaps, {row[4]} MB, HD {row[5]}, {row[6]} instructions interpreted each')

def scene(name, act=None):
    settle(); say(f'{name}: card {card()}'); shot(name.split()[0])   # which view was measured, and a picture of it
    measure(name)
    measure(f'{name}, pointer moving', act or sweep)
    settle()

english()
h0 = heard()
measure('opening film and story')                  # nothing pressed
end = time.time() + 120
while card() != BOOK:
    if time.time() > end: fail(f'no linking book: card {card()}')
    frames(150)
    if card() != BOOK: press('CROSS')
frames(300); scene('linking book (animation)')
for x, y, want in WAY[:2]: go(x, y, want, f'way{want}')
scene('dock')
for x, y, want in WAY[2:] + [(272, 150, 3604), (195, 131, 9960)]: go(x, y, want, f'way{want}')
scene('library front')
point(525, 170); measure('turning on the spot', turn); settle()
for _ in range(8):
    if card() == 9960: break
    click(525, 170); settle()
if card() != 9960: fail(f'the turns did not come back to the library front: card {card()}')
go(470, 160, 11521, 'library')
scene('library')
for x, y, want in [(272, 150, 46094), (272, 140, 46439), (272, 140, 48883), (209, 245, 48938), (212, 51, 74269), (270, 220, 74738)]:
    go(x, y, want, f'way{want}')
scene('journal page')
w = min(ROWS, key=lambda r: r[1])
print(f'speed: {len(ROWS)} measures of {SECONDS:.0f} s, slowest {w[0]} at {w[1]:.1f} pictures a second, '
      f'{sum(r[3] for r in ROWS)} sound gaps, up to {max(r[4] for r in ROWS)} MB, HD {w[5]}')
for r in ROWS: print(f'| {r[0]} | {r[1]:.1f} | {r[2]:.1f} | {r[3]} | {r[4]} | {r[6]} |')
sound_line(h0)
print('SPEED DONE')

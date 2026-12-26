#!/usr/bin/env python3
"""film.py <folder>: 30 seconds along PATH from the linking book, one picture for every picture the game makes (f0000.png and up, 640x480),
its sound (sound.wav) and take.txt. The path is played once picture by picture with its buttons noted, then played again from the same save
state at a stretch for the sound. Start it through run.sh with PSX_X_DEBUG_PAUSE=1 (the step commands)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dbg
from route import *

SECONDS = 30; NEED = SECONDS * 50
# ('click', x, y, card to wait for or None, pictures to stay after it)
PATH = [('click', 365, 105, 8336, 150), ('click', 255, 215, 2737, 150), ('click', 365, 208, None, 200), ('click', 140, 205, 5026, 150),
        ('click', 265, 140, 6798, 100), ('click', 265, 215, 7516, 100), ('click', 515, 150, 7902, 100), ('click', 255, 222, NOTE_VIEW, 150),
        ('click', 402, 297, NOTE, 200)]

def state(op):
    r = call('savestate', slot=4, op=op)
    if not r.get('ok'): fail(f'state {op}: {r}')
    real('step', frames=2, wait=True); end = time.time() + 20
    while call('savestate_status').get('pending'):
        if time.time() > end: fail(f'state {op} never happened')
        time.sleep(0.05)

OUT = os.path.abspath(sys.argv[1]); os.makedirs(f'{OUT}/frames', exist_ok=True)
real = dbg.call; pictures = 0; filming = False
def stepping(cmd, **kw):
    global pictures
    if cmd != 'step' or not filming: return real(cmd, **kw)
    for _ in range(kw['frames']):
        r = real('step', frames=1, wait=True)
        if not r.get('ok'): return r
        if pictures < NEED:
            if not real('screenshot_file', path=f'{OUT}/frames/f{pictures:04d}.png').get('ok'): fail('no picture')
            pictures += 1
    return {'ok': True}

start(); card0 = card()
r = call('pause')
if not r.get('ok'): fail(f'no pause (PSX_X_DEBUG_PAUSE=1 is missing): {r}')
dbg.STEPPED = True; dbg.call = stepping
state('save')
dbg.trace = []; filming = True
reached = []
for _, x, y, want, stay in PATH:
    if pictures >= NEED: break
    before = card(); click(x, y)
    if want is not None and before != want and not moved(before, 40): click(x, y - 12)      # the hand stopped just off the spot
    if want is not None:
        limit = time.time() + 120
        while card() != want and pictures < NEED:
            if time.time() > limit: fail(f'card {card()}, wanted {want}')
            dbg.frames(25)
    dbg.frames(stay); reached.append(card()); say(f'picture {pictures}: card {card()}')
if pictures < NEED: dbg.frames(NEED - pictures)
filming = False; runs, dbg.trace = dbg.trace, None; end = card()

def tap(): return real('audio_wav', path=f'{W}/logs/one.wav', tap=0, start=-1, count=1)['tap_total']
state('load'); first = tap(); done = 0; last = None
for buttons, n in runs:
    real('set_input', port=1, buttons=hex(buttons), connected=1)
    n_in = min(n, NEED - done)
    if n_in > 0:
        if not real('step', frames=n_in, wait=True).get('ok'): fail('no step')
        done += n_in
    if done >= NEED: break
last = tap()
r = real('audio_wav', path=f'{OUT}/sound.wav', tap=0, start=str(first), count=str(last - first))
if not r.get('ok'): fail(f'no sound: {r}')
miss = real('dispatch_stats').get('miss_total')
open(f'{OUT}/take.txt', 'w').write(f'''Myst (Europe) on macOS, the kit set up from the disc
pictures: frames/f0000.png to f{pictures - 1:04d}.png, {pictures}, every picture of the game, 50 a second, 640x480
sound: sound.wav, 44100 Hz stereo, {last - first} samples ({(last - first) / 44100:.2f} s), the same buttons played again from the same save state
cards passed: {card0} {" ".join(map(str, reached))}
played by a script, not a person
second play: card {card()} after the same buttons (first play ended on {end})
unknown dispatches: {miss}
''')
print(open(f'{OUT}/take.txt').read())
if miss != 0: fail('code was called that nobody translated')
print('FILM OK')

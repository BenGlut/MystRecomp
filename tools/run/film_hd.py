#!/usr/bin/env python3
"""film_hd.py <folder>: three still views seen from near, 500 pictures in all (10 s at 50 a second), as the window shows them: Atrus's
note, the library's door, a page of the Channelwood journal with the hand on it. Run it twice through run.sh, with PSX_STILL_HD_DIR=0 (the original views) and without (HD
Views), for two takes that differ only in the views. Needs PSX_X_DEBUG_PAUSE=1 and a window as large as the pictures wanted
([video] window_width in the build's game.toml). Writes f0000.png and up, and take.txt."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route import *

# (name, the way there: (x, y, card) clicks, or a step of its own; the hand, in VBlanks from the lower right corner (left, up); pictures)
def open_note(): click(402, 297); arrive(NOTE, 'note-open')
def close_note(): press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
SCENES = [
    ('note', WAY + [open_note], (0, 0), 170),
    ('door', [close_note, (272, 150, 3604), (195, 131, 9960)], (0, 0), 165),
    ('page', [(470, 160, 11521), (272, 150, 46094), (272, 140, 46439), (272, 140, 48883), (209, 245, 48938), (212, 51, 74269),
              (270, 220, 74738)], (30, 20), 165),
]
OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT, exist_ok=True)

def step(n=1):
    r = call('step', frames=n, wait=True)
    if not r.get('ok'): fail(f'step: {r}')

def grab(path):
    """The next picture the window is given, written to `path`."""
    before = call('present_shot_seq')['seq']
    r = call('present_shot', path=path)
    if not r.get('ok'): fail(f'no window picture: {r}')
    step()
    end = time.time() + 20
    while True:
        s = call('present_shot_seq')
        if s['seq'] != before: break
        if time.time() > end: fail('the window was never drawn')
        time.sleep(0.005)
    if not s['wrote']: fail(f'picture not written: {path}')

def size(path):
    d = open(path, 'rb').read(24)
    return int.from_bytes(d[16:20], 'big'), int.from_bytes(d[20:24], 'big')

start()
pictures, lines = 0, []
for name, way, (left, up), count in SCENES:
    for stop in way:
        if callable(stop): stop()
        else: go(*stop, f'way{stop[2]}')
    put(1, 'DOWN+RIGHT'); frames(200); put(1); frames(100)         # the hand against the corner: the same place in both takes
    settle()
    r = call('pause')
    if not r.get('ok'): fail(f'no pause (PSX_X_DEBUG_PAUSE=1 is missing): {r}')
    for keys, n in (('LEFT', left), ('UP', up)):                   # then moved a counted number of VBlanks, the game held
        if n: put(1, keys); step(n); put(1)
    step(10)
    for _ in range(100): step(); time.sleep(0.02)                  # an HD picture is loaded beside the game
    before = call('still_hd')
    first = pictures
    for _ in range(count):
        grab(f'{OUT}/f{pictures:04d}.png'); pictures += 1
    hd = call('still_hd')
    shown = hd.get('presented_hd', 0) - before.get('presented_hd', 0)
    lines.append(f'{name}: card {card()}, pictures f{first:04d} to f{pictures - 1:04d}, pointer {where()}, '
                 f'HD {"on" if hd.get("enabled") else "off"}, {shown} of them in HD, {hd.get("hd_dots", 0)} dots in HD')
    say(lines[-1])
    r = call('continue')
    if not r.get('ok'): fail(f'no continue: {r}')
w, h = size(f'{OUT}/f0000.png')
open(f'{OUT}/take.txt', 'w').write(f'{pictures} pictures, 50 a second, {w}x{h}\n' + '\n'.join(lines) + '\n')
print(open(f'{OUT}/take.txt').read())
print('FILM OK')

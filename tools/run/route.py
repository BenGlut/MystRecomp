#!/usr/bin/env python3
"""route.py save|load: Myst from the start, in English, every step waiting for the card number the game holds in memory.
  save  the island, the dock, Atrus's note by the library opened and closed, a save named A in the first block of card 1
  load  after a restart: that save loaded from the options, back where it was made
tools/run/run.sh build-release tools/run/route.py save   (then the same with load)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps import *
from myst import *

BOOK, NOTE_VIEW, NOTE = 9002, 8079, 25971     # the Myst linking book, the path where the note lies, the note held open
WAY = [(365, 105, 8336), (255, 215, 2737), (140, 205, 5026), (265, 140, 6798),        # the panel in the book, the dock, the stairs
       (265, 215, 7516), (515, 150, 7902), (255, 222, NOTE_VIEW)]                     # past the tower, up to the library path
LOAD_GAME, SAVE_GAME, BACK = (342, 88), (336, 128), (353, 268)                        # lines of the options book
SLOT, LETTER_A, OK = (92, 62), (158, 54), (182, 298)

def arrive(want, what, limit=60):
    end = time.time() + limit
    while card() != want:
        if time.time() > end: fail(f'{what}: card {card()}, wanted {want}')
        frames(25)
    frames(100); settle(); say(f'{what}: card {want}'); shot(what)

def start():
    reach('menu', lambda: card() == MENU, keys='CROSS START', limit=90); frames(100)
    click(91, 45)                                                                      # ENGLISH
    end = time.time() + 120
    while card() != BOOK:                                                              # the logos and the story: CROSS passes them
        if time.time() > end: fail(f'no linking book: card {card()}')
        frames(150)
        if card() != BOOK: press('CROSS')
    frames(300); settle(); say('the linking book'); shot('book')

def options():
    press('SELECT'); frames(300); shot('options')

def blocks():
    """The names the games gave their saves, read from card 1."""
    for f in sorted(os.listdir(f'{W}/saves-test')):
        d = open(f'{W}/saves-test/{f}', 'rb').read()
        names = [d[128 * k + 10:128 * k + 31].split(b'\0')[0].decode('latin1') for k in range(1, 16) if len(d) >= 0x2000 and d[128 * k] == 0x51]
        print(f'card file {f}: saves {names}')

mode = sys.argv[1]
start()
if mode == 'save':
    for x, y, want in WAY:
        click(x, y); arrive(want, f'view{want}')
    click(402, 297); arrive(NOTE, 'note-open')
    press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
    options(); click(*SAVE_GAME); frames(1800); shot('save-blocks')                   # the game looks at both cards first
    click(*SLOT); frames(300); shot('name')
    point(*LETTER_A); press('CROSS', hold=12); frames(100); shot('typed')
    point(*OK); press('CROSS', hold=12); frames(900); shot('saved')
    click(*BACK); arrive(NOTE_VIEW, 'back')
elif mode == 'load':
    options(); click(*LOAD_GAME); frames(1800); shot('load-blocks')
    click(*SLOT); arrive(NOTE_VIEW, 'loaded', limit=90)
else: fail(f'save or load, not {mode}')
blocks()
a = call('audio_stats'); print('sound:', [(t['name'], t['audible'], t['peak']) for t in a['taps']], 'underruns', a.get('out', {}).get('underruns'))
report()
print(f'ROUTE {mode} OK')

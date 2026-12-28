#!/usr/bin/env python3
"""age.py: from the boot to Stoneship, the first Age beyond the island, and the HD count of its views. The three pillar symbols that raise
the ship (snake, insect, leaf) are pressed by the fountain, the raised ship at the dock is boarded and the book in its cabin used. Every
step waits for the card number the game holds in memory. With HD Views on, the views looked at in Stoneship are counted as coverage.py does
(logs/coverage/stoneship.json and a window picture of each).
tools/run/run.sh build-release tools/run/age.py"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route import *

OUT = f'{W}/logs/coverage/stoneship'; VIEW = 544 * 333
SEEN, DOTS, MISSED = [], [0, 0], [0, 0]

#        x    y   card       what
SNAKE = [(272, 150, 3604, 'path'), (195, 131, 9960, 'library side'), (60, 190, 11357, 'toward the pillars'),
         (272, 160, 14569, 'fountain'), (450, 180, 80989, 'east pillars'), (283, 160, 39131, 'snake')]
INSECT = [(272, 315, 80989, 'east pillars again'), (65, 157, 33253, 'insect')]
LEAF = [(272, 315, 78996, 'north side'), (525, 200, 15587, 'library across the fountain'), (272, 150, 14817, 'past the fountain'),
        (525, 200, 80753, 'west pillars'), (525, 200, 14569, 'fountain again'), (30, 165, 33326, 'leaf')]
DOCK = [(272, 315, 81200, 'back from the leaf'), (20, 200, 15587, 'library across the fountain, ship up'), (272, 150, 14817, 'past it'),
        (272, 150, 11521, 'library door'), (20, 200, 11943, 'sea'), (20, 200, 11357, 'pillars'), (20, 100, 12224, 'planetarium'),
        (300, 200, 10238, 'boardwalk'), (470, 230, 9648, 'boardwalk end'), (470, 220, 2123, 'ship from above'), (240, 250, 7040, 'way down'),
        (290, 240, 6278, 'way down 2'), (290, 200, 6551, 'dock stairs'), (345, 200, 4495, 'dock'), (400, 170, 4734, 'dock end'),
        (20, 200, 2838, 'ship side'), (300, 230, 57582, 'cabin door')]
BOOK_IN_SHIP = [(280, 215, 57822, 'door open'), (272, 180, 58250, 'cabin'), (265, 115, 58602, 'chair'), (268, 185, 73177, 'book'),
                (300, 180, 77008, 'book open'), (372, 125, 3004, 'Stoneship')]
AGE = [(20, 100, 4785, 'left'), (20, 100, 5066, 'left again'), (525, 100, 4785, 'right'), (525, 100, 3004, 'arrival again'),
       (525, 100, 4355, 'right again'), (20, 100, 3004, 'arrival'), (420, 200, 7277, 'stairs'), (272, 150, 8277, 'up the stairs')]

def walk(way):
    for x, y, want, what in way: go(x, y, want, what.replace(' ', '-').replace(',', ''))

def press_symbol(x, y, what):
    click(x, y); frames(200); settle(limit=10, times=2); shot(f'pressed-{what}')

def look(what):
    """The part of the view drawn in HD, as coverage.py counts it; None when HD Views is off."""
    r = call('still_hd')
    if not r.get('ok') or not r.get('enabled'): return
    dots = min(r['hd_dots'], VIEW); DOTS[0] += dots; DOTS[1] += VIEW; MISSED[:] = [r['missed_pictures'], r['failed']]; SEEN.append(card())
    say(f'Stoneship: {what}, card {card()}, {100 * dots / VIEW:.1f}% of the view in HD')
    before = call('present_shot_seq')['seq']
    if call('present_shot', path=f'{OUT}/{len(SEEN):02d}-{card()}.png').get('ok'):
        end = time.time() + 10
        while call('present_shot_seq')['seq'] == before and time.time() < end: time.sleep(0.02)

def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); t0 = time.time(); gaps = underruns()
    start()
    for x, y, want in WAY: go(x, y, want, f'view{want}')
    walk(SNAKE); press_symbol(260, 154, 'snake'); walk(INSECT); press_symbol(262, 172, 'insect'); walk(LEAF); press_symbol(260, 154, 'leaf')
    walk(DOCK); walk(BOOK_IN_SHIP); look('arrival')
    for step in AGE:
        walk([step]); look(step[3])
    if DOTS[1]:
        json.dump({'first Age (Stoneship)': DOTS}, open(f'{W}/logs/coverage/stoneship.json', 'w'), indent=1)
        print(f'coverage: Stoneship: {100 * DOTS[0] / DOTS[1]:.1f}% of {len(SEEN)} looks, {len(set(SEEN))} different views {sorted(set(SEEN))}; '
              f'{MISSED[0]} decoded views missing from the pack, {MISSED[1]} pictures failed')
    print(f'age: {time.time() - t0:.0f} s, sound gaps {underruns() - gaps}'); report(); print('ROUTE age OK')

if __name__ == '__main__': main()

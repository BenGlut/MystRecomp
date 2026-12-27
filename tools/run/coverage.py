#!/usr/bin/env python3
"""coverage.py <english|french|german|italian|spanish>: with HD Views on, how many dots of each view shown are drawn in HD, scene by
scene: the start and its films, the menus, the island, then the note and a journal in the library. Writes logs/coverage/<language>.json
({scene: [dots in HD, dots of the views looked at]}, for docs/hd-coverage.json) and a window picture of every look beside it.
tools/run/run.sh build-release tools/run/coverage.py french"""
import json, os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route, steps
from route import *

lang = sys.argv[1]
AT = {'english': (91, 38), 'french': (436, 80), 'german': (436, 48), 'spanish': (274, 66), 'italian': (108, 84)}[lang]   # the first menu
OUT = f'{W}/logs/coverage/{lang}'; shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
VIEW = 544 * 333                                   # the dots of a view
SCENES, MISSED = {}, [0, 0]

def grab(path):
    """The next picture the window is given: what the player sees."""
    before = call('present_shot_seq')['seq']
    if not call('present_shot', path=path).get('ok'): return
    end = time.time() + 10
    while call('present_shot_seq')['seq'] == before and time.time() < end: time.sleep(0.02)

def look(scene, what, still=True):
    if still: settle(limit=10, times=2)
    r = call('still_hd')
    if not r.get('ok') or not r.get('enabled'): fail(f'HD Views is not on: {r}')
    dots = min(r['hd_dots'], VIEW); MISSED[:] = [r['missed_pictures'], r['failed']]
    s = SCENES.setdefault(scene, [0, 0]); s[0] += dots; s[1] += VIEW
    say(f'{scene}: {what}, card {card()}, {100 * dots / VIEW:.1f}% of the view in HD')
    grab(f'{OUT}/{sum(v[1] for v in SCENES.values()) // VIEW:02d}-{what.replace(" ", "-")}.png')

def opening():
    """The language chosen in the first menu, then the logos and the story, looked at as they play."""
    reach('menu', lambda: card() == MENU, keys='CROSS START', limit=90); frames(500); look(f'menus {lang}', 'language menu')
    for dy in (0, -6, 6, -10):
        click(AT[0], AT[1] + dy)
        if route.moved(MENU, 8): break
    else: fail('the language menu does not answer')
    end = time.time() + 120; n = 0
    while card() != BOOK:
        if time.time() > end: fail(f'no linking book: card {card()}')
        frames(150); n += 1; look('start and intro', f'start {n}', still=False)
        if card() != BOOK: press('CROSS')
    frames(300); settle()

def walk(way, scene):
    for x, y, want in way: go(x, y, want, f'view{want}'); look(scene, f'view {want}')

try:
    opening()
    look(f'island {lang}', 'linking book')
    walk(WAY, f'island {lang}')
    click(402, 297); arrive(NOTE, 'note-open'); look(f'note and journal {lang}', 'note'); press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
    walk([(272, 150, 3604), (195, 131, 9960), (470, 160, 11521)], f'island {lang}')
    walk([(272, 150, 46094), (272, 140, 46439), (272, 140, 48883), (209, 245, 48938), (212, 51, 74269), (270, 220, 74738)],
         f'note and journal {lang}')
    options(); look(f'menus {lang}', 'options book')
    click(*LOAD_GAME); frames(1800); look(f'menus {lang}', 'load screen')
    report(); print(f'COVERAGE {lang} OK')
finally:
    json.dump(SCENES, open(f'{W}/logs/coverage/{lang}.json', 'w'), indent=1)
    for k, (a, b) in SCENES.items(): print(f'coverage: {k}: {100 * a / b:.1f}% of {b // VIEW} views')
    print(f'coverage: {MISSED[0]} decoded views missing from the pack, {MISSED[1]} pictures failed')

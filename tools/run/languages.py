#!/usr/bin/env python3
"""languages.py <french|german|spanish|italian> save|load: the save and load routes, the language chosen in the first menu.
Pictures kept: menu, options book, the note held open (save); load screen and the view after the load (load), in logs/lang/.
tools/run/run.sh build-release tools/run/languages.py french save   (then load)"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route, steps
from route import *

lang, mode = sys.argv[1], sys.argv[2]
AT = {'french': (436, 80), 'german': (436, 48), 'spanish': (274, 66), 'italian': (108, 84)}[lang]   # the words on the first menu
OUT = f'{W}/logs/lang/{lang}-{mode}'; shutil.rmtree(OUT, ignore_errors=True)

def chosen():
    reach('menu', lambda: card() == MENU, keys='CROSS START', limit=90); frames(500); shot('language')
    for dy in (0, -6, 6, -10):
        click(AT[0], AT[1] + dy)
        if route.moved(MENU, 8): return say(f'{lang} chosen')
    fail('the language menu does not answer')

route.english = chosen
start()
try:
    if mode == 'save':
        for x, y, want in WAY: go(x, y, want, f'view{want}')
        click(402, 297); arrive(NOTE, 'note-open'); press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
        options(); click(*SAVE_GAME); frames(1800); shot('save-blocks')
        click(*SLOT); frames(300); shot('name'); name_and_confirm(); shot('saved')
        click(*BACK); arrive(NOTE_VIEW, 'back'); blocks()
    else:
        load(); blocks()
    a = call('audio_stats'); print('underruns', a.get('out', {}).get('underruns'))
    report(); print(f'ROUTE {lang} {mode} OK')
finally:
    shutil.copytree(f'{W}/logs/shots', OUT, dirs_exist_ok=True)

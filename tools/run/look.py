#!/usr/bin/env python3
"""look.py [seconds]: the first look at Myst. Waits on the game's own memory, presses CROSS only when nothing moves, and at each new card
(one screen of the game) keeps a picture, the memory and how the screen was drawn. Output in logs/look and logs/shots (never in a commit).
tools/run/run.sh build-release tools/run/look.py"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps import *
import steps

CARD = 0x80070618                        # g_nCardID, printed by the game at 0x8001e880 (xref.py on the string at 0x80010DC0)
NEXT = 0x8007061C                        # the card GotoCardID asked for
NAME = 0x8007067C                        # text printed after the card number at 0x8001e8a8
LIMIT = float(sys.argv[1]) if len(sys.argv) > 1 else 240
OUT2 = f'{W}/logs/look'; os.makedirs(OUT2, exist_ok=True)

def state():
    return u32(CARD), u32(NEXT), ram(NAME, 32).split(b'\0')[0].decode('latin1')

def keep(tag, card):
    shot(f'{tag}-card{card}')
    with open(f'{OUT2}/{tag}-card{card}.ram', 'wb') as f:
        for a in range(0, 0x200000, 0x1000): f.write(ram(0x80000000 + a, 0x1000))
    draw = {c: call(c) for c in ('gpu_state', 'gpu_opcodes', 'mdec_state', 'a0_history', 'display_timing')}
    json.dump(draw, open(f'{OUT2}/{tag}-card{card}.json', 'w'))

print('video:', call('vblank_rate'), flush=True)
t0 = time.time(); seen = []; old = None; still = 0; last_card = None; n = presses = 0
while time.time() - t0 < LIMIT:
    card, nxt, name = state()
    new = pixels(shot('look')); steps._n -= 1          # one file for all the looks
    os.replace(f'{OUT}/{steps._n + 1:03d}-look.png', f'{OUT}/now.png')
    moved = not same(old, new, 0.01); old = new; still = 0 if moved else still + 1
    if card != last_card:
        say(f'card {card} (asked {nxt}) "{name}"'); last_card = card; still = 0
    if still == 2 and card not in seen and len(seen) < 14:
        seen.append(card); n += 1; keep(f'{n:02d}', card)
    if still >= 5:
        key = 'START' if presses % 6 == 5 else 'CROSS'
        say(f'press {key} on card {card}'); press(key); presses += 1; still = 0
    frames(50); time.sleep(0.2)
shot('end')
print('cards:', seen, 'presses:', presses)
for c in ('vblank_rate', 'gpu_state', 'gpu_opcodes', 'mdec_state', 'dirty_ram_stats', 'audio_stats', 'sio_state'):
    try: print(c, json.dumps(call(c))[:600])
    except (OSError, ValueError) as e: print(c, 'no answer', e)
report()
print('LOOK OK: now look at logs/shots')

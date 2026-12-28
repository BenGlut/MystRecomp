#!/usr/bin/env python3
"""visit.py <minutes>: the island, and the Ages beyond it, visited by hand while the game stays open. Orders are read, one a line, as they are
added to logs/visit/cmd:
  start          from the boot to the path by the library (route.WAY)     load      the game's save from the options
  boot           the language menu, the story passed, the linking book    q         end
  age            from the boot to the arrival in Stoneship (age.py)
  c:x,y          click there (view dots, 544x332) and wait               p:x,y     point there
  h:x,y,n        point there and hold CROSS for n frames                 d:x,y,x2,y2  hold CROSS at x,y, move to x2,y2, let go
  k:KEY          press a key                                             w:n       wait n frames
  save:N load:N  write or read save state N
Every order leaves logs/visit/NNN-order-card.png and a line in logs/visit/done: the card the game is on, the pointer, and with HD Views on
the part of the view drawn in HD. An order that fails says so there and the game goes on.
tools/run/run.sh build-release tools/run/visit.py 40"""
import os, shutil, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route import *

OUT = f'{W}/logs/visit'; CMD, DONE = f'{OUT}/cmd', f'{OUT}/done'
VIEW = 544 * 333

def hd():
    r = call('still_hd')
    if not r.get('ok') or not r.get('enabled'): return 'HD off'
    return f'{100 * min(r["hd_dots"], VIEW) / VIEW:.1f}% HD, missed {r["missed_pictures"]}, failed {r["failed"]}'

def steer(x2, y2):
    """The pointer moved to x2,y2 with CROSS held: levers and wheels are dragged."""
    for _ in range(150):
        x, y = where(); dx, dy = x2 - x, y2 - y
        if abs(dx) <= 8 and abs(dy) <= 8: return
        keys = [k for k in ('RIGHT' if dx > 8 else 'LEFT' if dx < -8 else '', 'DOWN' if dy > 8 else 'UP' if dy < -8 else '') if k]
        put(1, '+'.join(['CROSS'] + keys)); frames(max(2, min(8, max(abs(dx), abs(dy)) // 12))); put(1, 'CROSS'); frames(3)

def order(a):
    op, _, v = a.partition(':'); n = [] if op == 'k' else [int(x) for x in v.split(',') if x]
    if op == 'start':
        start()
        for x, y, want in WAY: go(x, y, want, f'view{want}')
    elif op == 'boot': start()
    elif op == 'age':
        import age
        order('start'); age.to_stoneship()
    elif op == 'load' and not n: load()
    elif op in ('save', 'load'):
        r = call('savestate', op=op, slot=n[0]); assert r.get('ok'), r; frames(200); settle()
    elif op == 'c':
        before = card(); click(*n); moved(before, 4); frames(150); settle(limit=20)
    elif op == 'h':
        point(*n[:2]); frames(10); press('CROSS', hold=n[2]); frames(150); settle(limit=20)
    elif op == 'd':
        point(*n[:2]); frames(10); put(1, 'CROSS'); frames(30); steer(*n[2:]); frames(30); put(1); frames(150); settle(limit=20)
    elif op == 'p': point(*n); frames(40)
    elif op == 'k': press(v); frames(150); settle(limit=20)
    elif op == 'w': frames(n[0])
    else: raise ValueError(f'unknown order {a}')

def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); open(CMD, 'w').close()   # an earlier visit's orders are not played again
    end = time.time() + 60 * float(sys.argv[1]); last = time.time(); read = n = 0
    while time.time() < min(end, last + 900):                                          # a quarter of an hour without an order ends it
        lines = open(CMD).read().split('\n')[:-1]
        if read >= len(lines): time.sleep(1); continue
        a = lines[read].strip(); read += 1; last = time.time()
        if not a: continue
        if a == 'q': break
        said = ''
        try: order(a)
        except (Exception, SystemExit) as e: said = f' FAILED {e}'
        n += 1; name = f'{n:03d}-{a.replace(":", "_").replace(",", "_")}-{card()}'
        r = call('screenshot_file', path=f'{OUT}/{name}.png'); frames(3)
        with open(DONE, 'a') as f:
            f.write(f'{name}: card {card()} pointer {where()}, {hd()}{said}{"" if r.get("ok") else " no picture"}\n')
        last = time.time()
    report(); print(f'VISIT OK: {n} orders')

if __name__ == '__main__': main()

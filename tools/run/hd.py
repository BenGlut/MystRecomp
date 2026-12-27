#!/usr/bin/env python3
"""hd.py [views]: with HD Views on, walk the island and count what the framework says about each view shown.
  Start, the dock, the stairs, the library path, the note, then turns and steps at random until `views` (30) different views were seen.
  Fails when a view the game decoded is not in the pack, or when no frame was shown in HD. Prints the game's memory at the end.
tools/run/run.sh build-release tools/run/hd.py"""
import os, random, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps import *
from myst import *
from route import NOTE, NOTE_VIEW, WAY, go, arrive, start, underruns

def stats():
    r = call('still_hd')
    if not r.get('ok') or not r.get('enabled'): fail(f'HD Views is not on: {r}')
    return r

def memory():
    pid = subprocess.run(['lsof', '-t', '-iTCP:4378', '-sTCP:LISTEN'], capture_output=True, text=True).stdout.split()
    if not pid: return 0
    return int(subprocess.run(['ps', '-o', 'rss=', '-p', pid[0]], capture_output=True, text=True).stdout or 0) // 1024

VIEW = 544 * 333      # the dots of a view
COVER = []            # per look: the share of the view shown in HD

def look(views):
    c = card(); r = stats(); views.add(c); COVER.append(r['hd_dots'] / VIEW)
    say(f"card {c}: {r['presented_hd']} of {r['frames']} frames in HD, {r['known_decodes']} views known, {r['missed_pictures']} missed, "
        f"{100 * COVER[-1]:.0f}% of the view in HD, {memory()} MB, {len(views)} views")
    shot(f'hd-{c}')

def main():
    wanted = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    start(); views = set(); f0, gaps = frame(), underruns(); look(views)
    for x, y, want in WAY: go(x, y, want, f'view{want}'); look(views)
    click(402, 297); arrive(NOTE, 'note-open'); look(views); press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
    pick = random.Random(1); stuck = 0
    for _ in range(400):
        if len(views) >= wanted: break
        before = card()
        x, y = pick.choice(((525, 170), (20, 170), (272, 170), (272, 150), (272, 170), (300, 200)))
        click(x, y); frames(150)
        if card() == before: stuck += 1; continue
        settle(limit=10, times=2); look(views)
    r = stats(); a = call('audio_stats'); host = next(t for t in a['taps'] if t['name'] == 'host')
    print(f"hd: {len(views)} views, {r['presented_hd']} of {r['frames']} frames in HD, {r['known_decodes']} decodes known, "
          f"{r['missed_pictures']} missed, {r['loaded']} pictures loaded, {r['failed']} failed, memory {memory()} MB, "
          f"sound gaps {underruns() - gaps}, host {host['frames']} frames, audible {host['audible']}, {stuck} clicks without effect")
    low = sorted(COVER)[len(COVER) // 10]
    print(f'hd: share of the view in HD, lowest {100 * min(COVER):.0f}%, 9 looks in 10 at least {100 * low:.0f}%')
    if r['missed_pictures'] or r['failed'] or r['presented_hd'] < r['frames'] // 2 or low < 0.8: fail('a view without HD')
    if len(views) < wanted: fail(f'only {len(views)} views')
    print('HD OK')

if __name__ == '__main__': main()

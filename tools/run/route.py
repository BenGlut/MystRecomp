#!/usr/bin/env python3
"""route.py save|load|switch|intro|explore|soak [minutes]: Myst from the start, in English, every step waiting for the card number the game holds in memory.
  save    the island, the dock, Atrus's note by the library opened and closed, a save named A in the first block of the right-hand card
  load    after a restart: that save loaded from the options, back where it was made
  switch  the marker switch on the dock thrown: a picture before and after
  intro   the logos and the opening film played to the end, nothing pressed; their sound in logs/intro.wav
  explore after save: the save loaded, then forward from the library path, a picture and the card number after each step
  soak    after save: for 30 minutes, the note opened and closed, a few views visited, the save loaded again. Fails under 49
          pictures a second over the whole run, on a sound gap or on code nobody translated
tools/run/run.sh build-release tools/run/route.py save   (then the same with load)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steps import *
from myst import *
import steps

BOOK, NOTE_VIEW, NOTE = 9002, 8079, 25971     # the Myst linking book, the path where the note lies, the note held open
WAY = [(365, 105, 8336), (255, 215, 2737), (140, 205, 5026), (265, 140, 6798),        # the panel in the book, the dock, the stairs
       (265, 215, 7516), (515, 150, 7902), (255, 222, NOTE_VIEW)]                     # past the tower, up to the library path
LOAD_GAME, SAVE_GAME, BACK = (342, 88), (336, 128), (353, 268)                        # lines of the options book
SLOT, OK = (328, 73), (180, 290)                                                      # SLOT: the first block of the right-hand card
YES = (183, 254)                                                                      # "Load : MYST A": Yes
SWITCH = (365, 208)                                                                   # the lever on top of the box at the end of the dock

def arrive(want, what, limit=60):
    end = time.time() + limit
    while card() != want:
        if time.time() > end: fail(f'{what}: card {card()}, wanted {want}')
        frames(25)
    frames(100); settle(); say(f'{what}: card {want}'); shot(what)

def moved(before, limit):
    """True once the card is no longer `before`, False after `limit` seconds."""
    end = time.time() + limit
    while card() == before:
        if time.time() > end: return False
        frames(25)
    return True

def go(x, y, want, what, limit=60):
    """Click and arrive on card `want`; a click that changes nothing is tried again a little to the side."""
    for dx, dy in ((0, 0), (0, -12), (0, 12), (-16, 0), (16, 0)):
        before = card(); click(x + dx, y + dy)
        if before == want or moved(before, limit): break
    arrive(want, what, limit)

def english():
    reach('menu', lambda: card() == MENU, keys='CROSS START', limit=90); frames(500); shot('language')
    for y in (38, 32, 44, 26):                                                         # ENGLISH; the hand may stop a few units off
        click(91, y)
        if moved(MENU, 8): return
    fail('the language menu does not answer')

def start():
    english()
    end = time.time() + 120
    while card() != BOOK:                                                              # the logos and the story: CROSS passes them
        if time.time() > end: fail(f'no linking book: card {card()}')
        frames(150)
        if card() != BOOK: press('CROSS')
    frames(300); settle(); say('the linking book'); shot('book')

def options():
    press('SELECT'); frames(300); shot('options')

def saves():
    """The names the games gave their saves, by card file (the program may keep its cards one folder down)."""
    found = {}
    for folder, _, files in os.walk(f'{W}/saves-test'):
        for f in sorted(f for f in files if f.endswith('.mcd')):
            d = open(os.path.join(folder, f), 'rb').read()
            found[os.path.relpath(os.path.join(folder, f), W)] = [d[128 * k + 10:128 * k + 31].split(b'\0')[0].decode('latin1')
                                                                  for k in range(1, 16) if len(d) >= 0x2000 and d[128 * k] == 0x51]
    return found

def blocks(): print('cards:', saves())

def name_and_confirm():
    """A letter then OK on the name screen, until a card holds the save. A key answers over part of its picture only."""
    for spot in ((168, 62), (164, 58), (172, 66), (160, 62), (176, 60)):
        point(*spot); press('CROSS', hold=12); frames(100); shot('typed')
        point(*OK); press('CROSS', hold=12); frames(900)
        if any(saves().values()): say(f'saved with the letter at {spot}'); return
    fail('no card holds a save')

def sound_total(tap=0): return call('audio_wav', path=f'{W}/logs/one.wav', tap=tap, start=-1, count=1).get('tap_total', 0)      # none yet: no answer

def intro():
    """Two records of the last 90 s at most: intro.wav what the game sends out (tap 0), intro-cd.wav what it reads from the disc (tap 1)."""
    english(); first = [sound_total(0), sound_total(1)]; t0 = time.time(); n = 0; seen = []
    while card() != BOOK:
        if time.time() - t0 > 300: fail(f'the opening never ends: card {card()}')
        if card() not in seen: seen.append(card())
        shot(f'intro{n:02d}'); n += 1; frames(250)
        if n in (4, 8): print('spu:', {k: v for k, v in call('spu_status').items() if k in ('ctrl', 'main_l', 'main_r', 'cd_l', 'cd_r', 'reverb_on')})
    for tap, name in ((0, 'intro'), (1, 'intro-cd')):
        end = sound_total(tap); count = min(end - first[tap], 44100 * 90)
        if count <= 0: print(f'{name}: nothing came in'); continue
        r = call('audio_wav', path=f'{W}/logs/{name}.wav', tap=tap, start=str(end - count), count=str(count))
        print(f'{name}: {r}')
    print(f'intro: cards {seen}, {time.time() - t0:.0f} s')

def slot():
    """A click on the first block of the right-hand card, until its box opens: the pointer stops up to 8 units off its target,
    which can be outside the block."""
    before = pixels(shot('blocks'))
    for dy in (0, -12, 12, -20, 20):
        click(SLOT[0], SLOT[1] + dy); frames(300)
        if not same(before, pixels(shot('slot')), 0.01): return                           # a grey box over grey: 1.6 to 3 % changes
    fail('no block of the right-hand card answers')

def load(view=NOTE_VIEW):
    """Loads the save. The card number changes before the load screen is gone, so the end is read on the picture."""
    options(); click(*LOAD_GAME); frames(1800); shot('load-blocks'); slot(); asked = pixels(shot('load-ask'))
    f0, t0 = frame(), time.time()
    def gone(limit):
        end = time.time() + limit
        while time.time() < end:
            look = pixels(shot('look')); steps._n -= 1
            if not same(asked, look, 0.3) and card() == view: return True
            frames(25)
        return False
    for dx, dy in ((0, 0), (8, -6), (-8, 6)):                                          # Yes answers over part of its picture only
        point(YES[0] + dx, YES[1] + dy); press('CROSS', hold=12)
        if gone(60): break
    else: fail(f'the load screen stays: card {card()}')
    say(f'load: the view shows {frame() - f0} pictures of the game ({time.time() - t0:.1f} s) after Yes')
    arrive(view, 'loaded', limit=90)

def underruns(): return call('audio_stats').get('out', {}).get('underruns') or 0

def heard():
    """(time, frames the sound device has read): taken twice, it says whether the sound was really taken at its normal speed."""
    return time.time(), next(t for t in call('audio_stats')['taps'] if t['name'] == 'host')['frames']

def sound_line(before):
    """A count of sound gaps counts only when the device read the sound: `bridge-pull`, and close to one second of sound each second."""
    after = heard(); a = call('audio_stats'); o = a.get('out', {}); rate = next(t for t in a['taps'] if t['name'] == 'host')['rate']
    print(f'sound: device read {(after[1] - before[1]) / rate:.1f} s in a run of {after[0] - before[0]:.1f} s '
          f'({(after[1] - before[1]) / rate / (after[0] - before[0]):.3f}), active {o.get("active")}, mode {o.get("mode")}, '
          f'gaps {o.get("underruns")}, overflow drops {o.get("overflow_drops")}')

def wait(want, limit=40):
    end = time.time() + limit
    while card() != want:
        if time.time() > end: return False
        frames(25)
    frames(100); return True

def explore():
    load()
    for i, (x, y) in enumerate(((272, 150), (272, 150), (272, 170), (272, 150), (272, 150))):
        click(x, y); frames(600); settle(); say(f'step {i}: card {card()}'); shot(f'explore{i}-{card()}')

TOUR = ((525, 3604), (20, 9960), (525, 10238), (20, 9960))                             # from the library path: x of the click, card reached

def soak(minutes):
    load(); gaps = underruns(); t0 = mark = time.time(); f0 = fm = frame(); laps = 0; off = []; views = set(); h0 = heard()
    while time.time() - t0 < minutes * 60:
        click(402, 297)
        if wait(NOTE): views.add(NOTE); frames(100); press('CROSS')
        else: off.append((laps, 'note', card()))
        wait(NOTE_VIEW)
        for x, want in TOUR:
            click(x, 170)
            if not wait(want): off.append((laps, want, card()))
            frames(300); views.add(card())
        load(); laps += 1
        if time.time() - mark >= 60:
            say(f'lap {laps}: {(frame() - fm) / (time.time() - mark):.2f} pictures a second, card {card()}, sound gaps {underruns() - gaps}')
            mark, fm = time.time(), frame()
        if len(off) > 8: fail(f'the loop keeps losing its way: {off}')
    rate = (frame() - f0) / (time.time() - t0); shot('soak-end')
    a = call('audio_stats'); host = next(t for t in a['taps'] if t['name'] == 'host')
    print(f'soak: {(time.time() - t0) / 60:.1f} minutes, {laps} laps, {rate:.2f} pictures a second, sound gaps {underruns() - gaps}, views {sorted(views)}, off the path {off}')
    print(f'sound: host {host["frames"]} frames = {host["frames"] / 44100:.1f} s, audible {host["audible"]}; overflow drops {a.get("out", {}).get("overflow_drops")}')
    sound_line(h0); report()
    if rate < 49 or underruns() > gaps: fail('too slow or a sound gap')

def main():
    mode = sys.argv[1]
    if mode != 'intro': start()
    if mode == 'intro': intro()
    elif mode == 'switch':
        for x, y, want in WAY[:2]: go(x, y, want, f'view{want}')
        before = pixels(shot('switch-before')); click(*SWITCH); frames(300); settle(); after = pixels(shot('switch-after'))
        print(f'switch: card {card()}, picture {"unchanged" if same(before, after, 0.001) else "changed"}')
    elif mode == 'save':
        for x, y, want in WAY: go(x, y, want, f'view{want}')
        click(402, 297); arrive(NOTE, 'note-open')
        press('CROSS'); arrive(NOTE_VIEW, 'note-closed')
        options(); click(*SAVE_GAME); frames(1800); shot('save-blocks')                   # the game looks at both cards first
        print('mc_status:', call('mc_status')); print('card reads:', call('card_read_summary'))
        slot(); shot('name')
        name_and_confirm(); shot('saved')
        click(*BACK); arrive(NOTE_VIEW, 'back')
    elif mode == 'load': load()
    elif mode == 'explore': explore()
    elif mode == 'soak': soak(float(sys.argv[2]) if len(sys.argv) > 2 else 30)
    else: fail(f'save, load, switch, intro, explore or soak, not {mode}')
    if mode in ('save', 'load'): blocks()
    a = call('audio_stats'); print('sound:', [(t['name'], t['audible'], t['peak']) for t in a['taps']], 'underruns', a.get('out', {}).get('underruns'))
    report()
    print(f'ROUTE {mode} OK')

if __name__ == '__main__': main()

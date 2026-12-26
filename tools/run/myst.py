"""myst.py: what every Myst route shares: the card on screen and the pointer, read in the game's memory, so that a route does not
count frames of a held button.
  from steps import *
  from myst import *
  find_pointer()        looks the pointer up again, on a screen where it can move (the language menu)
  point(x, y)           move the pointer there, in the game's own coordinates
  click(x, y)           point there, then CROSS
  settle()              wait until the screen stands still"""
import array, time
import steps
from steps import call, fail, frames, press, put, ram, say, shot, pixels, same, u32

CARD = 0x80070618                        # g_nCardID, printed by the game at 0x8001e880
MENU = 9000                              # the language menu
POINTER = [0x80070C34, 0x80070C36]       # x and y, signed halfwords (found with find_pointer on the menu); picture = game + (55, 78)

def s16(a): return int.from_bytes(ram(a, 2), 'little', signed=True)
def card(): return u32(CARD)
def where(): return (s16(POINTER[0]), s16(POINTER[1])) if POINTER else None

def find_pointer():
    """The halfwords that follow RIGHT/LEFT (x) and DOWN/UP (y) and stand still otherwise; x and y lie side by side."""
    def snapshot(): return array.array('h', ram(0x80000000, 0x200000))
    def hold(key): put(1, key); frames(8); put(1); frames(10)
    s = [snapshot()]
    for key in ('RIGHT', 'DOWN', 'LEFT', 'UP'):
        hold(key); s.append(snapshot())
    frames(20); s.append(snapshot())
    a, r, d, l, u, idle = s
    xs = [i for i in range(len(a)) if r[i] > a[i] and d[i] == r[i] and l[i] < d[i] and u[i] == l[i] and idle[i] == u[i] and 0 <= a[i] < 1024]
    ys = {j for j in range(len(a)) if r[j] == a[j] and d[j] > r[j] and l[j] == d[j] and u[j] < l[j] and idle[j] == u[j] and 0 <= a[j] < 1024}
    say(f'pointer: {len(xs)} words move like x, {len(ys)} like y')
    pairs = [(i, j) for i in xs for j in (i + 1, i + 2, i - 1) if j in ys]
    for i, j in pairs[:20]:
        print(f'  x 0x{0x80000000 + 2 * i:08X} = {a[i]} then {r[i]}   y 0x{0x80000000 + 2 * j:08X} = {a[j]} then {d[j]}')
    if not pairs: fail('no pointer found: the d-pad does not move it, or it is kept in another form')
    POINTER[:] = [0x80000000 + 2 * pairs[0][0], 0x80000000 + 2 * pairs[0][1]]

def point(tx, ty):
    for _ in range(150):
        x, y = where(); dx, dy = tx - x, ty - y
        if abs(dx) <= 8 and abs(dy) <= 8: say(f'pointer at {x},{y}'); return True
        keys = [k for k in ('RIGHT' if dx > 8 else 'LEFT' if dx < -8 else '', 'DOWN' if dy > 8 else 'UP' if dy < -8 else '') if k]
        put(1, '+'.join(keys)); frames(max(2, min(8, max(abs(dx), abs(dy)) // 12))); put(1); frames(3)
    say(f'pointer stopped at {where()}, wanted {tx},{ty}'); return False

def click(tx, ty):
    ok = point(tx, ty); frames(10); press('CROSS'); return ok

def settle(limit=30, times=4):
    """Until the picture and the card are the same `times` times in a row; False after `limit` seconds (a screen that always moves)."""
    end = time.time() + limit; old = None; last = None; still = 0
    while time.time() < end:
        new = pixels(shot('look')); steps._n -= 1; c = card()
        still = still + 1 if c == last and same(old, new, 0.01) else 0; old, last = new, c
        if still >= times: return True
        frames(25)
    return False

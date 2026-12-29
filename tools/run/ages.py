#!/usr/bin/env python3
"""ages.py all | stone [N] | mech | selen | channel: Stoneship played to its end, from the boot: its pumps, the chest and its key, the hatch, the generator,
the compass under water, then the book on the table and the link back to Myst. Each click and each value waited for is read in
the game's own scripts (tools/run/edoc.py). A save state is written before each part (slot N = 3..7); `stone N` starts again
from that state instead of from the boot. `mech`, `selen` and `channel` go from the state written back on Myst into the three
other Ages, up to their first view; `mech again` (and so on) starts at the Age's puzzle from the state written there. `all` does the four in one run of the game (`all N`: from the
state N of Stoneship).
tools/run/run.sh build-release tools/run/ages.py all"""
import os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route import *
import age

HD = []                                                            # (card, share of the view in HD) of each view looked at

def hd():
    r = call('still_hd')
    if r.get('ok') and r.get('enabled'):
        HD.append((card(), min(r['hd_dots'], 544 * 333) / (544 * 333)))
        if HD[-1][1] < 0.95: say(f'card {card()}: {100 * HD[-1][1]:.1f}% in HD')

def var(off, size=4):
    """A variable of the game's scripts."""
    return int.from_bytes(ram(u32(u32(0x800704AC) + 4) + off, size), 'little')

def wait_for(ok, what, limit=60):
    end = time.time() + limit
    while not ok():
        if time.time() > end: fail(f'{what}: card {card()}, pointer {where()}')
        frames(5)

def aim(x, y, tol=4):
    """The pointer on x,y give or take `tol`: point() stops 8 units away, beside the small buttons."""
    point(x, y)
    for i in range(40):
        px, py = where(); dx, dy = x - px, y - py
        if abs(dx) <= tol and abs(dy) <= tol: return
        keys = [k for k in ('RIGHT' if dx > tol else 'LEFT' if dx < -tol else '', 'DOWN' if dy > tol else 'UP' if dy < -tol else '') if k]
        put(1, '+'.join(keys)); frames(2 + i // 6 % 2); put(1); frames(4)        # a press of one frame moves nothing
    say(f'the pointer stays at {where()}, wanted {x},{y}')

def click(x, y): aim(x, y); frames(10); press('CROSS')

def hop(x, y, want, limit=90):
    """route.go without its wait for a still picture: the generator of Stoneship runs for under 7 minutes."""
    for dx, dy in ((0, 0), (0, -12), (0, 12), (-16, 0), (16, 0)):
        before = card(); glide(x + dx, y + dy, 9, soft=True); aim(x + dx, y + dy)        # fast, then exact: some ways are narrow
        if not (dx or dy): hd()                                           # the pointer moves again once the view stands
        frames(6); press('CROSS', after=10)
        if before == want or moved(before, 8): break
    wait_for(lambda: card() == want, f'card {want}, power {var(0xa96)}', limit); frames(10); say(f'card {want} stream {stream()}')

def stream():
    """The game's ambient sound stream: its callbacks and the flag a sound effect waits on; the SPU's interrupt."""
    s = call('spu_status'); return u32(0x80070CC8), u32(0x80070CD4), s.get('irq_flag'), s.get('irq_addr'), s.get('ctrl')

def path(steps_, limit=90):
    """'(x,y)> card' one after the other; '(x,y)x2> card' is a door: a click to open it, another to pass."""
    for x, y, door, want in re.findall(r'\((\d+),(\d+)\)(x2)?> (\d+)', steps_):
        x, y, want = int(x), int(y), int(want)
        if door: click(x, y); wait_for(lambda: var(0x834) == 2, 'the door'); frames(25)
        hop(x, y, want, limit)

def inside(x0, y0, x1, y1):
    """The pointer inside a small hotspot: point() stops up to 8 units away, then short taps bring it in."""
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; point(cx, cy)
    for i in range(60):
        px, py = where()
        if x0 < px < x1 and y0 < py < y1: return
        keys = [k for k in ('RIGHT' if px <= x0 else 'LEFT' if px >= x1 else '', 'DOWN' if py <= y0 else 'UP' if py >= y1 else '') if k]
        put(1, '+'.join(keys)); frames(2 + i // 20); put(1); frames(6)
    fail(f'the pointer stays at {where()}, wanted {x0}..{x1}, {y0}..{y1}')

def glide(tx, ty, limit=30, soft=False):
    """The pointer brought over with the d-pad held, not tapped. For 8 s after some moves it does not answer, and a d-pad held
    since then may stay unheard: after two seconds without a move it is released and pressed again. `soft`: give up quietly."""
    end = time.time() + limit; last = None; still = 0
    while time.time() < end:
        x, y = where(); dx, dy = tx - x, ty - y
        keys = [k for k in ('RIGHT' if dx > 8 else 'LEFT' if dx < -8 else '', 'DOWN' if dy > 8 else 'UP' if dy < -8 else '') if k]
        if not keys: put(1); frames(3); return
        still = still + 1 if (x, y) == last else 0; last = (x, y)
        if still >= 40: put(1); frames(6); still = 0
        put(1, '+'.join(keys)); frames(1)
    put(1)
    if not soft: fail(f'the pointer stays at {where()}, wanted {tx},{ty}')

def quick(x, y, want):
    """A click as soon as the pointer is there, and the card it leads to: for the match and the tree, that do not wait."""
    glide(x, y); press('CROSS'); wait_for(lambda: card() == want, f'card {want}', 30); frames(10)

def arrived(name):
    """The first view of an Age, once it stands."""
    frames(500); settle(); hd(); say(f'{name}: card {card()}, {100 * HD[-1][1]:.1f}% of the view in HD' if HD else f'{name}: card {card()}'); shot(name.lower())

def click_until(x, y, ok, what):
    """A click that the game did not take is made again: one in a long walk was lost."""
    for i in range(4):
        click(x, y); end = time.time() + 8
        while time.time() < end:
            if ok(): return
            frames(5)
        say(f'{what}: click {i + 1} not taken, pointer {where()}, power {var(0xa96)}, busy {var(0x13ce)}')
    stuck(what); fail(f'{what}: card {card()}, pointer {where()}')

def stuck(what):
    """What the game is doing when it takes no click: is its script running, what the drive does, then a state to look at."""
    for i in range(3):
        print('stuck:', card(), var(0xa96), var(0x13ce), var(0xb86), var(0x13d2), 'stream', stream(), call('spu_status'), flush=True)
        print('stuck voices:', call('spu_voices'), flush=True)
        frames(600)
    say(f'{what}: after half a minute more: card {card()}, power {var(0xa96)}, vb86 {var(0xb86)}')

def animation(limit=60):
    frames(25); wait_for(lambda: var(0x13ce) == 0, 'an animation', limit); frames(25)

def pump(x, want):
    """A button of the pumps under the umbrella."""
    wait_for(lambda: not (var(0xace) or var(0xad2) or var(0xad6)), 'the pumps')
    click_until(x, 158, lambda: var(0xabe) == want, f'pump {want}'); say(f'pumps: {want}'); shot(f'pump{want}')
    wait_for(lambda: not (var(0xace) or var(0xad2) or var(0xad6)), 'the pumps')

TO_PUMPS = '(52,166)> 4785 (222,201)> 11348 (260,192)> 11707 (270,208)> 11823 (268,192)> 12033'
FROM_PUMPS = '(491,166)> 12443 (272,200)> 12578 (269,205)> 13046 (249,208)> 13219 (265,212)> 4355'
DOWN = '(334,156)> 5269 (308,177)> 5411 (263,141)> 5866 (267,219)> 6360 (248,166)> 13528 (247,264)> 19307'
UP = '(276,166)> 6623 (245,198)> 6838 (256,226)> 7102 (272,204)> 4785'
AGAIN = '(222,201)> 11348 (260,192)> 11707 (270,208)> 11823 (268,192)> 12033'

def chest():
    """Lighthouse drained, the chest's valve opened and shut, lighthouse flooded again: the chest floats, the key is in it."""
    path(TO_PUMPS); pump(327, 2); path(FROM_PUMPS); path(DOWN)
    path('(272,251)> 21557 (258,260)> 23638 (279,200)> 24202 (285,254)> 24357 (205,232)> 27062')
    click(129, 296); wait_for(lambda: var(0xafa) == 0, 'the chest empties'); animation(); shot('valve-open')
    click(129, 296); wait_for(lambda: var(0xaf2) == 0, 'the valve shuts'); animation()
    path('(272,166)> 24357 (417,156)> 25223 (289,166)> 25863 (262,166)> 26476 (329,196)> 26625 (299,166)> 14325 ' + UP + ' ' + AGAIN)
    pump(219, 0); path(FROM_PUMPS); path(DOWN)
    click_until(320, 277, lambda: var(0xb06, 4) == 1, 'the chest opens'); animation(); shot('chest-open')
    click_until(254, 223, lambda: var(0xafe) == 1, 'the key'); frames(50); say('the key is in the hand'); shot('key')

def hatch():
    """The hatch at the top of the lighthouse unlocked, then the generator cranked."""
    path('(466,108)> 13801', 120)
    click_until(216, 96, lambda: var(0xb56) == 0, 'the hatch unlocks'); animation(); shot('unlocked')
    click_until(259, 74, lambda: var(0xb4a) == 1, 'the hatch opens'); animation()
    path('(259,74)> 27714 (455,166)> 2260')
    crank(); shot('charged')

def crank():
    """The generator to its top (10000): the book's door wants power left at the end, and the script walks slowly."""
    aim(269, 259); frames(10); put(1, 'CROSS'); wait_for(lambda: var(0xa96) >= 9900, f'the generator charges, {var(0xa96)}', 90); put(1); frames(10)
    say(f'generator: {var(0xa96)}')

def water():
    """Down from the generator, the passages drained, the ship's stairs down to the panel under water."""
    crank()
    path('(486,166)> 27714 (273,256)> 28050 (273,192)> 13801 (479,166)> 13829 (278,167)> 14325 ' + UP + ' ' + AGAIN)
    say(f'power left: {var(0xa96)}'); pump(273, 1); path(FROM_PUMPS)
    path('(79,189)> 7277 (272,183)> 8277 (239,203)> 8776 (48,166)> 9375 (268,166)> 32358 (270,166)> 32643 (234,162)> 32964 '
         '(274,174)> 33179 (268,198)> 33288 (273,178)> 33592')
    click_until(358, 223, lambda: var(0xb86) == 1, 'the panel opens'); animation(); shot('panel')
    path('(358,223)> 44083 (270,158)> 41982 (273,191)> 42238 (272,193)> 42296 (270,180)> 42593 (278,291)> 40420')

def compass():
    """The one button of the compass rose that lights the ship: any other cuts the power."""
    if not var(0xa96): fail('the generator ran out before the compass')
    say(f'power left at the compass: {var(0xa96)}'); inside(358, 218, 371, 235); shot('compass-aim'); say(f'compass: pointer {where()}'); press('CROSS'); wait_for(lambda: var(0xaae) == 1 or var(0xa96) == 0, 'the compass', 30)
    if var(0xaae) != 1: fail('the wrong button: the power is cut')
    say('the lights of the ship are on'); animation(); shot('lights')
    path('(272,40)> 42593 (90,170)> 42851 (273,178)> 43252 (277,198)> 43330 (274,189)> 43543 (266,205)> 44006 (331,160)> 30263 '
         '(256,172)> 30666 (273,152)> 30890 (287,186)> 31136 (262,166)> 31259 (270,166)> 32230 (258,166)> 7674 (507,156)> 7846 '
         '(320,201)> 11348 (260,192)> 11707 (270,208)> 11823 (268,192)> 12033')

def book():
    """The ship's hold drained; down to the table that turns, and the book to Myst."""
    pump(219, 0); path(FROM_PUMPS)
    path('(484,166)> 5066 (269,267)> 16772 (267,200)> 16949 (268,214)> 17160 (273,202)> 17526 (240,142)> 18133 (267,222)> 18382 '
         '(264,207)> 18589 (247,208)> 18724 (277,189)> 19153 (273,209)> 19700 (279,300)> 15664')
    click_until(281, 183, lambda: var(0xb92) == 1, 'the table turns'); animation(); shot('table')
    path('(275,138)> 15666 (270,166)> 15667')
    path('(378,119)> 44018', 180)
    say('back on Myst'); shot('myst')

def press_until(x, y, ok, what, limit=60):
    """CROSS held on x,y until ok()."""
    point(x, y); frames(10); put(1, 'CROSS'); end = time.time() + limit
    while not ok():
        if time.time() > end: put(1); fail(f'{what}: card {card()}, pointer {where()}')
        frames(2)
    put(1); frames(10)

def held(x2, y2):
    """The pointer towards x2,y2 with CROSS held, one tap."""
    x, y = where(); dx, dy = x2 - x, y2 - y
    keys = [k for k in ('RIGHT' if dx > 8 else 'LEFT' if dx < -8 else '', 'DOWN' if dy > 8 else 'UP' if dy < -8 else '') if k]
    put(1, '+'.join(['CROSS'] + keys)); frames(4); put(1, 'CROSS'); frames(3)

LIBRARY = ('(272,277)> 46439 (90,166)> 48298 (110,166)> 46851 (266,184)> 49958 (264,156)> 11357 (282,207)> 14569 '
           '(293,146)> 15359 (297,187)> 15974 (420,157)> 17571')                                  # from the library, card 44018
TO_VILLAGE = '(279,185)> 16774 (265,181)> 16155 (261,190)> 15587 (262,151)> 14817'

def mechanical():
    """The clock at 2:40, its bridge, the three weights of the tower, then the book in the great wheel."""
    path(LIBRARY + ' (48,166)> 17084 (347,188)> 17319 (237,179)> 22896 (181,259)> 21716 (242,298)> 22299')
    for x, y, n in ((210, 205, 8), (300, 208, 2)):
        for _ in range(n): click(x, y); animation()
    say(f'clock: {var(0x8ff)} {var(0x8fb)}'); shot('clock')
    click_until(346, 253, lambda: var(0x907, 1) == 1, 'the bridge'); frames(900); shot('bridge')               # v13ce stays set on this card after the bridge's video
    path('(272,166)> 21716 (302,134)> 57311 (255,166)> 60085 (320,210)x2> 70105')

def mechanical_weights():
    """The three weights of the tower (the flag of the bridge's video stays set from here on), the gear, the book."""
    weights = lambda: (var(0x9b2), var(0x9b6), var(0x9ba))
    seen = []
    lever_up = lambda v: (frames(25), wait_for(lambda: var(v) == 0, 'the lever comes back'), frames(100))
    press_until(201, 155, lambda: (seen.append(var(0x9b6)) or (any(seen) and not var(0x9b6))), 'the left weight'); lever_up(0x9c2)
    say(f'weights: {weights()}')
    for _ in range(2):
        before = var(0x9b2); press_until(336, 156, lambda: var(0x9b2) != before, 'the right weight'); lever_up(0x9c6)
        say(f'weights: {weights()}')
    say(f'weights: {weights()}'); shot('weights'); wait_for(lambda: var(0x840) == 1, f'the gear, weights {weights()}', 30)
    path('(488,166)> 71232 (280,193)> 60372 (278,166)> 60452 (321,166)> 60828 (197,166)> 22764 (271,182)> 18553 (225,196)> 18304 '
         '(371,202)> 19240 ' + TO_VILLAGE + ' (418,139)> 12224 (281,189)> 10238 (354,259)> 9648 (342,213)> 2123 (134,224)> 7040 '
         '(281,185)> 6278 (246,176)> 5726 (315,173)> 10316 (211,152)> 10973 (328,189)> 59796 (270,193)> 64050 (268,219)> 43221 '
         '(265,170)> 72560')
    path('(367,135)> 17290', 180); arrived('Mechanical')

SLIDERS = ((202, 261), (219, 241), (236, 236), (253, 253), (270, 264))                           # x, the position of the tone

def selenitic():
    """59 volts for the spaceship, its five tones, the lever, the book."""
    path(LIBRARY + ' (287,183)> 44417 (318,186)> 28930 (261,215)> 44564 (259,176)> 33668 (253,181)> 33976 (274,222)> 34228 '
         '(276,211)> 34394 (337,190)> 34663 (390,205)> 43558 (268,189)> 35918')
    for x, y in ((352, 244), (359, 274), (391, 274), (396, 291)):                                  # buttons of 17x14 dots
        inside(x, y, x + 17, y + 14); frames(10); press('CROSS'); frames(60)
    wait_for(lambda: var(0x850) == 59, f'59 volts, {var(0x85c)} asked', 30); say(f'power: {var(0x850)} volts'); shot('volts')
    path('(499,166)> 36329 (274,188)> 34888 (269,167)> 35305 (256,196)> 35524 (206,198)> 44138 (299,165)> 35605 (275,189)> 40600 '
         '(277,185)> 56481 (307,168)> 40799 (269,209)> 18697 (140,204)> 19240 ' + TO_VILLAGE + ' (127,189)> 11943 (297,229)> 26663 '
         '(423,165)> 12527 (349,223)> 13071 (254,227)> 13372 (273,224)> 13712 (202,197)> 55197 (281,191)x2> 55730 (273,172)> 55938')

def selenitic_sliders():
    """The five sliders set to the five tones, the lever that plays them, the book."""
    for i, (x, want) in enumerate(SLIDERS):
        value = lambda: var(0x4d4 + 4 * i)
        bx, by, w, h = (var(o + 4 * i) for o in (0x4c0, 0x4d4, 0x4e8, 0x4fc))
        say(f'slider {i}: knob {bx},{by} {w}x{h}')
        inside(bx + 2, by + 1, bx + w - 2, by + h - 1); frames(10); put(1, 'CROSS'); frames(20)
        if var(0x510 + 4 * i) != 1: fail(f'the knob of slider {i} is not held')
        for k in range(200):
            if value() == want: break
            put(1, 'CROSS+' + ('UP' if value() > want else 'DOWN')); frames(1 + k // 60); put(1, 'CROSS'); frames(6)
        put(1); frames(20); say(f'slider {i}: {value()}, wanted {want}')
        if abs(value() - want) > (1 if i in (0, 3) else 0): fail(f'slider {i} is at {value()}')
    shot('sliders'); inside(318, 218, 332, 228); frames(10); put(1, 'CROSS'); frames(20); end = time.time() + 30
    while var(0x568) != 1:
        if time.time() > end: fail(f'the lever: pointer {where()}')
        held(325, 331)                                                       # the last notch is 83 dots lower
    put(1); wait_for(lambda: var(0x13ce) == 1, 'the five tones', 90); frames(100); shot('book')
    click(266, 87); wait_for(lambda: card() == 45136, 'the link to Selenitic', 180); arrived('Selenitic')

# Channelwood's water, from the arrival to the linking book back to Myst. The shorter ways are taken when the game's own
# setting (va82, its animated walks) is off, so both sets are here.
CHW = [{'tank1': '(479,166)> 28810 (278,201)> 28195 (312,205)> 27804 (247,192)> 27330 (212,176)> 26717 (281,198)> 2465',
        'tank2': '(330,187)> 20241 (264,186)> 19870', 'tank2b': '(226,201)> 19212 (290,202)> 18775 (323,221)> 18197 (270,201)> 17667',
        'tank3': '(330,185)> 13949 (242,188)> 13553 (227,198)> 13049 (266,175)> 12417 (299,168)> 11997 (265,166)> 11327 (305,181)> 9075 (273,174)> 9420 (293,166)> 9721 (270,171)> 9781 (265,174)> 10036 (318,166)> 10298 (290,166)> 10669 (235,166)> 10780 (261,182)> 21064 (369,301)> 6746',
        'v4': '(272,126)> 21064 (490,166)> 4459 (273,177)> 6971 (276,188)> 7283 (266,188)> 7663 (260,184)> 7761 (263,191)> 8059 (337,187)> 8323 (282,156)> 8635 (260,183)> 8881 (226,177)> 11029 (256,166)> 11657 (248,181)> 12062 (289,180)> 12547 (311,189)> 13268 (264,196)> 13703 (182,195)> 17626 (256,189)> 17973 (227,204)> 18638 (278,184)> 19143 (366,199)> 19459 (265,192)> 20137 (177,202)> 2153 (262,198)> 26492',
        'bridge': '(181,184)> 29021 (276,186)> 29603 (360,187)> 30164 (269,195)> 30631 (305,196)> 31118 (265,201)> 31551',
        'lever2': '(364,210)> 36725 (286,194)> 37272 (284,186)> 37667 (292,202)> 38264 (255,190)> 38861 (305,199)> 39330 (256,197)> 39809 (223,202)> 40222 (257,198)> 40846 (479,166)> 42420 (255,191)> 42940 (271,197)> 43268 (256,200)> 43979',
        'v3': '(486,166)> 44229 (242,202)> 43713 (217,193)> 43125 (278,194)> 42690 (56,166)> 41077 (283,187)> 40631 (321,203)> 40121 (263,189)> 39528 (224,198)> 39075 (259,198)> 38457 (220,212)> 38065 (269,197)> 37442 (277,201)> 37065 (251,204)> 31961 (250,175)> 31432 (214,205)> 30934 (271,197)> 30460 (183,196)> 29713 (274,209)> 29197 (345,197)> 26717 (281,198)> 2465 (48,166)> 20680 (283,189)> 21498 (172,202)> 23887 (64,166)> 24265',
        'v2': '(327,197)> 21506 (253,190)> 20934 (494,166)> 2153 (52,166)> 2465',
        'lift': '(493,166)> 2153 (262,198)> 26492 (181,184)> 29021 (276,186)> 29603 (360,187)> 30164 (269,195)> 30631 (305,196)> 31118 (265,201)> 31551 (364,210)> 36725 (286,194)> 37272 (284,186)> 37667 (292,202)> 38264 (255,190)> 38861 (305,199)> 39330 (256,197)> 39809 (223,202)> 40222 (257,198)> 40846 (246,206)> 41960 (272,194)> 41466'},
       {'tank1': '(479,166)> 28810 (386,177)> 27330 (137,190)> 2465', 'tank2': '(421,189)> 19870', 'tank2b': '(193,168)> 17667',
        'tank3': '(337,73)> 9721 (301,87)> 10298 (176,32)> 10780 (261,182)> 21064 (369,301)> 6746',
        'v4': '(272,126)> 21064 (490,166)> 4459 (287,208)> 7283 (191,208)> 8323 (282,156)> 8635 (260,183)> 8881 (111,124)> 13703 (182,195)> 17626 (166,174)> 19143 (398,193)> 20137 (116,194)> 26492',
        'bridge': '(227,150)> 31551',
        'lever2': '(518,166)> 38264 (307,138)> 40222 (257,198)> 40846 (479,166)> 42420 (348,179)> 43979',
        'v3': '(486,166)> 44229 (191,147)> 41960 (481,166)> 42194 (448,151)> 38457 (125,174)> 37065 (251,204)> 31961 (87,159)> 29713 (274,209)> 29197 (422,194)> 2465 (48,166)> 20680 (201,164)> 23887 (64,166)> 24265',
        'v2': '(419,192)> 20934 (494,166)> 2153 (52,166)> 2465',
        'lift': '(493,166)> 2153 (262,198)> 26492 (227,150)> 31551 (518,166)> 38264 (307,138)> 40222 (181,153)> 41466'}]

def switch(k): return var(0x15aa + 4 * k)

def pull(x, y, to, ok, what):
    """A handle of Channelwood: CROSS held on it, the pointer drawn towards `to`, until ok()."""
    aim(x, y); frames(10); put(1, 'CROSS'); frames(20); end = time.time() + 60
    while not ok():
        if time.time() > end: put(1); fail(f'{what}: card {card()}, pointer {where()}')
        held(*to)
    put(1); frames(20)

def valve(k, x, y, want):
    """Valve k, seen at x,y on this card, turned on (want) or off; the close-up is left by a click beside the wheel."""
    here = card(); click(x, y); wait_for(lambda: card() in (86839, 87418, 87249), f'valve {k}', 30); frames(40)
    close = card()
    if bool(switch(k)) != want:
        (sx, sy), end = {86839: ((273, 179), 318 if want else 232), 87418: ((259, 169), 205 if want else 306),
                         87249: ((279, 176), 238 if want else 326)}[close]
        aim(sx, sy); frames(10); put(1, 'CROSS'); frames(20)
        for _ in range(40):
            if abs(where()[0] - end) <= 8: break
            held(end, sy)
        frames(10); put(1); frames(30)
        wait_for(lambda: bool(switch(k)) == want, f'valve {k} turns, {switch(k)}', 20)
    say(f'valve {k}: {switch(k)}'); shot(f'valve{k}-{int(want)}')
    click(40, 40); wait_for(lambda: card() == here, f'back from valve {k}', 30); frames(10)

def water_to_the_bridge(way):
    say(f'water: walks {var(0xa82)}, tank {var(0x1536)}, valves {[switch(k) for k in range(6)]}')
    path(way['tank1']); valve(2, 288, 288, True)
    path(way['tank2']); valve(1, 286, 277, False); path(way['tank2b']); valve(0, 287, 285, True)
    path(way['tank3'])
    if not var(0x1536): click_until(270, 174, lambda: var(0x1536) == 1, 'the tank\'s tap')
    animation(); say('the tank is open'); shot('tank')
    path(way['v4']); valve(4, 241, 284, True)
    path(way['bridge']); state('save', 2)

def channelwood_water(resume=False):
    way = CHW[1 if var(0xa82) else 0]
    if not resume: water_to_the_bridge(way)
    pull(216, 222, (216, 300), lambda: var(0x1566) == 1, 'the bridge\'s handle'); animation(); say('the bridge is out'); shot('bridge')
    path(way['lever2']); click_until(305, 272, lambda: var(0x1582) == 1, 'the second handle'); animation(); shot('handle2')
    path(way['v3']); valve(3, 296, 295, True)
    path(way['v2']); valve(2, 288, 288, False)
    path(way['lift'])
    click_until(271, 173, lambda: var(0x155e) == 1, 'the lift\'s door'); animation()
    click(333, 182) if var(0x155e) != 1 else click(271, 173)
    wait_for(lambda: card() == 44320, 'into the lift', 60); animation(); shot('lift')
    click_until(185, 177, lambda: card() == 85464, 'the lift\'s door shuts'); animation()
    pull(426, 222, (426, 310), lambda: var(0x1612) == 1, 'the lift\'s handle'); wait_for(lambda: card() == 85642, 'the lift goes up', 120)
    animation(); say('up in the lift'); shot('lift-up')
    click_until(268, 181, lambda: card() == 101798, 'out of the lift'); animation()
    hop(312, 179, 86090); hop(265, 253, 100694); hop(273, 168, 100894); hd(); shot('book-back')
    click_until(376, 117, lambda: card() == 44018, 'the book back to Myst');     # its window, not the page around it
    frames(300); settle(); hd(); say(f'back on Myst: card {card()}'); shot('back')

def channelwood():
    """The safe (724), the match and the boiler, the tree raised and let down, the lift inside it."""
    path(LIBRARY + ' (48,166)> 17084 (146,230)> 17825 (256,184)> 21343 (194,203)x2> 36854 (507,166)> 37341 (443,174)> 37618')

def channelwood_tree():
    """The safe, the match and the pilot light, the tree, the lift."""
    for x, n in ((224, 7), (241, 2), (263, 4)):
        for _ in range(n): click(x, 153); animation()
    say(f'safe: {var(0x920)} {var(0x928)} {var(0x924)}'); point(203, 199); frames(10); put(1, 'CROSS'); frames(20); end = time.time() + 30
    while card() != 37940:
        if time.time() > end: fail(f'the safe: card {card()}')
        held(203, 260)
    put(1); frames(100); animation()
    click_until(246, 244, lambda: var(0x912, 1) == 1, 'the box of matches'); animation()
    click_until(271, 247, lambda: var(0x7f0) == 1, 'a match'); frames(30)
    aim(226, 245); wait_for(lambda: var(0x7f0) == 2, 'the match lit')
    quick(38, 166, 36854); quick(269, 183, 36943); glide(206, 309); aim(206, 309); wait_for(lambda: var(0x958) == 1, f'the pilot light, match {var(0x7f0)}'); shot('pilot')
    press_until(520, 175, lambda: var(0x908) >= 25, 'the gas', 90); wait_for(lambda: var(0x95c) >= 1200, f'the tree rises', 90); say(f'tree: {var(0x95c)}')
    press_until(468, 175, lambda: var(0x93c) == 0, 'the gas shut', 90); wait_for(lambda: var(0x960, 1) == 1, 'the tree sinks')
    for x, y, want in ((82, 166, 37341), (272, 198, 21170), (46, 166, 19652), (481, 179, 31619), (217, 192, 31932), (263, 208, 32178)):
        quick(x, y, want); say(f'card {want}, tree {var(0x95c)}')
    glide(285, 165); wait_for(lambda: var(0x95c) < 500, f'the lift on its way, tree {var(0x95c)}', 60)
    while card() != 45039:                                           # a press is lost while the floor's picture is loaded
        if var(0x95c) < 400: fail(f'the lift has gone by, tree {var(0x95c)}, pointer {where()}')
        press('CROSS')
    say(f'in the lift, tree {var(0x95c)}'); frames(30); wait_for(lambda: var(0x95c) < 100, 'the tree down', 90)
    path('(281,166)> 45222 (274,198)> 45561 (280,214)> 77210 (273,167)> 77588')
    path('(375,123)> 28497', 180); arrived('Channelwood')
    state('save', 1); channelwood_water()

STONE = [chest, hatch, water, compass, book]                       # state slot 3 is written before chest, 4 before hatch, ...
AGES = dict(mech=(mechanical, mechanical_weights, 9), selen=(selenitic, selenitic_sliders, 10),   # walk, puzzle, the state
            channel=(channelwood, channelwood_tree, 11))                                          # between them

GAPS = [0]                                                          # the sound gaps before the run began

def state(op, slot):
    before = underruns()
    r = call('savestate', op=op, slot=slot); assert r.get('ok'), r
    frames(100 if op == 'save' else 300)
    if op == 'load': settle()
    say(f'state {slot} {op}: sound gaps {underruns() - before} here, {underruns() - GAPS[0]} in all')

def stoneship(first=0):
    if first: state('load', first); say(f'from state {first}: card {card()}')
    else:
        for x, y, want in WAY: go(x, y, want, f'view{want}')
        age.to_stoneship()
    print(f'on arrival: pumps {var(0xabe)}, chest water {var(0xafa)}, hatch lock {var(0xb56)}, power {var(0xa96)}', flush=True)
    for i, part in enumerate(STONE[max(first - 3, 0):], max(first - 3, 0)):
        state('save', i + 3); say(f'part {part.__name__} (state {i + 3}), card {card()}'); part()
    state('save', 8)

def other(what, again=False):
    walk, puzzle, slot = AGES[what]
    if again: state('load', slot); say(f'from state {slot}: card {card()}')
    else:
        state('load', 8); say(f'from the library: card {card()}'); walk(); state('save', slot)
    puzzle()

def main():
    what = sys.argv[1]; first = (int(sys.argv[2]) if sys.argv[2].isdigit() else 1) if len(sys.argv) > 2 else 0
    if what not in ('all', 'stone', 'water', *AGES): fail(f'all, stone, water, {", ".join(AGES)}, not {what}')
    start(); GAPS[0] = underruns(); t0 = time.time(); f0 = frame()
    if what in ('all', 'stone'): stoneship(first)
    if what == 'water':                     # from Channelwood's arrival (state 1), or `water 2` from its bridge (state 2)
        state('load', 2 if first == 2 else 1); channelwood_water(first == 2)
    for a in AGES:
        if what in ('all', a): other(a, first and what == a)
    r = call('still_hd')
    if HD: print(f'HD: {100 * sum(v for _, v in HD) / len(HD):.1f}% of {len(HD)} looks at {len({c for c, _ in HD})} views, '
                 f'{sum(v >= 0.95 for _, v in HD)} looks over 95% ({round(sum(v for _, v in HD) * 544 * 333)} dots of {len(HD) * 544 * 333}), missed {r["missed_pictures"]}, failed {r["failed"]}')
    print(f'ages: {(time.time() - t0) / 60:.1f} minutes, {(frame() - f0) / (time.time() - t0):.2f} pictures a second, '
          f'sound gaps {underruns() - GAPS[0]}'); report(); print(f'ROUTE ages {what} OK')

if __name__ == '__main__': main()

#!/usr/bin/env python3
"""edoc.py <disc .cue or .bin | file.OUT> [--age NAME] [card ... | bg] [--all] [--path FROM TO]: the hotspots of a card and what they do,
read from the game's own scripts (`EDOC` files, one per Age) on the player's disc. Static: nothing is run, nothing is written.
  --age    which script of the disc: mystis (default), channel, selen, mechan, stone, dunny, lang. An extracted .OUT needs none.
  --all    keep the picture, sound and cursor calls, which are left out otherwise
  --path   the fewest clicks from a card to another (only clicks that go there in some state: their conditions are printed)
Without a card: the list of cards; `bg`: what runs on every card (timers, card changes). A click point is in the game's 544x332 view.
Handlers: press / click are the button going down / up, idle runs every frame; inferred from their use: `event` is a video ending, ev6 / ev7
the pointer entering / leaving. `vXXX` is a script variable: the word at offset 0xXXX of
the data block, in RAM at *(*(0x800704ac)+4) + 0xXXX. Below 0x1622 it is the saved game (first values in DATA.DAT), kept from Age to Age.

The format, from the interpreter in SLES_002.18 (step at 0x80015f34, operand at 0x80015344, events in the loop at 0x8001e120):
chunks `tag size checksum` (tags reversed), CODE and DATA followed by FXUP; BACK, CARD and BUTT are tables of 52-byte records (id,
parent, event bits, x y w h, one u16 code offset per event bit from byte 20). An instruction is one byte: bit 7 set, an operation with an
operand (push, pop, call, jmp, enter, ret, drop); clear, stack arithmetic or compare. Bits 4-6 are the condition."""
import os, re, struct, sys
from bisect import bisect_left
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'study'))

AGES = ['mystis', 'channel', 'selen', 'mechan', 'stone', 'dunny', 'lang']                  # the order GotoStack numbers them in
EXT = ('printf GotoCardID SetBGPict SetPict GotoStack Hide GrabPict GrabPictPre SetSubPict SetSubPictPost SetAnim SetAnimXY '
       'SetAnimCentre SetVideo SetVideoXY EnableDebug FreeBuff GetMouseX GetMouseY GetPosX GetPosY Line PlotInRect SetWipe SetScroll '
       'TriggerEvent PlayAudio PlayStream SaveStackPos RestoreStackPos SetLanguage ClearVram SetCursor Register RegisterFX PlaySpotFX '
       'SetNumPages SetSubtitle EnableMouse EnableCommandKeys IsNTSC').split()
NOISE = set('printf SetBGPict SetPict GrabPict GrabPictPre SetSubPict SetSubPictPost SetAnimCentre SetVideo SetVideoXY FreeBuff '
            'SetWipe PlayAudio PlaySpotFX Register RegisterFX SetCursor SetNumPages SetSubtitle ClearVram'.split())
EVENTS = ['close', 'open', 'click', 'press', 'ev4', 'idle', 'ev6', 'ev7', 'event', 'leave card', 'ev10', 'enter card']
CONDS = {1: '!=', 2: '==', 3: '??', 4: '<', 5: '>', 6: '<=', 7: '>='}
NOT = {'!=': '==', '==': '!=', '<': '>=', '>=': '<', '>': '<=', '<=': '>', '??': '!??'}
VERBOSE = False

class Module:
    def __init__(self, blob):
        self.chunks, p, last = {}, 0, None
        while p + 12 <= len(blob):
            tag, size = blob[p:p + 4][::-1].decode('latin1'), struct.unpack_from('<I', blob, p + 4)[0]
            if not tag.isalpha() or p + 12 + size > len(blob): break
            body = bytearray(blob[p + 12:p + 12 + size])
            if tag == 'FXUP':                                                             # relocations of the section before
                for (w,) in struct.iter_unpack('<I', body):
                    off, n, ref = w & 0xfffff, 4 if w >> 31 else 2, w >> 20 & 0xff
                    v = int.from_bytes(last[off:off + n], 'little') - (0x8000 if ref == 1 else 0)
                    last[off:off + n] = (v % (1 << 8 * n)).to_bytes(n, 'little')
            else: self.chunks[tag] = body
            if tag in ('CODE', 'DATA'): last = body
            p = (p + 12 + size + 3) & ~3
        if 'CODE' not in self.chunks: raise SystemExit('not an EDOC script file')
        self.code = bytes(self.chunks['CODE'])
        self.backs, self.cards, self.buttons = self.table('BACK'), self.table('CARD'), self.table('BUTT')
        self.memo = {}

    def table(self, tag):
        out, d = [], self.chunks.get(tag, b'')
        for k in range(len(d) // 52):
            r = d[52 * k:52 * k + 52]; ident, parent, bits = struct.unpack_from('<III', r)
            handlers = {e: struct.unpack_from('<H', r, 20 + 2 * e)[0] for e in range(12) if bits >> e & 1}
            out.append(dict(id=ident, parent=parent, rect=struct.unpack_from('<4H', r, 12), on=handlers, cursor=r[50]))
        return out

    def card(self, ident): return next((c for c in self.cards if c['id'] == ident), None)
    def buttons_of(self, ident): return [b for b in self.buttons if b['parent'] == ident]

    def click_point(self, button):
        """The centre of the rectangle, or the nearest point to it that no later button covers (a later one is on top)."""
        x, y, w, h = button['rect']; on = self.buttons_of(button['parent'])
        above = [b for b in on[on.index(button) + 1:] if b['rect'][2] == 544 or {2, 3, 4, 6, 7} & b['on'].keys()]   # others let it through
        inside = lambda b, px, py, m: b['rect'][0] - m <= px < b['rect'][0] + b['rect'][2] + m and b['rect'][1] - m <= py < b['rect'][1] + b['rect'][3] + m
        cx, cy = x + w // 2, y + (min(y + h, 332) - y) // 2
        for margin in (8, 0):                                                              # the pointer can stop 8 units off
            free = [(px, py) for px in range(x + min(margin, w // 3), min(x + w, 544) - min(margin, w // 3), 2)
                    for py in range(y + min(margin, h // 3), min(y + h, 332) - min(margin, h // 3), 2)
                    if not any(inside(b, px, py, margin) for b in above)]
            if free: return min(free, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
        return cx, cy

    # ---- instructions ----
    def operand(self, pc):
        c, b = self.code, self.code[pc]; mode = b >> 4
        word = lambda p, n: int.from_bytes(c[p:p + n], 'little')
        if mode <= 6:
            kind = b >> 2 & 3; n = (0, 1, 2, 4)[kind]
            value = b & 3 if kind == 0 else word(pc + 1, n)
            pc += 1 + n
            if mode in (5, 6): value += word(pc, 2); pc += 2
            return mode, value, None, pc
        if mode == 7: return 7, 0, None, pc + 1
        n = {8: 2, 9: 2, 10: 4, 11: 1}[mode]; value = word(pc + 1, n); pc += 1 + n; flag = None
        if mode != 8 and b & 1: flag = c[pc]; pc += 1
        return mode, value, flag, pc

    def decode(self, pc):
        b = self.code[pc]; cond = b >> 4 & 7
        if not b & 0x80: return pc + 1, cond, b & 15, None
        mode, value, flag, nxt = self.operand(pc + 1)
        return nxt, cond, 0x80 | b & 15, (mode, value, flag)

    # ---- decompiler ----
    def flow(self, entry):
        """address -> instruction, and address -> depth of the value stack on arrival."""
        ins, depth, todo = {}, {entry: 0}, [entry]
        while todo:
            pc = todo.pop()
            if pc in ins or pc >= len(self.code): continue
            nxt, cond, op, o = ins[pc] = self.decode(pc); d = depth[pc]
            if o and o[0] in (2, 4, 6): d -= 1
            if op in (0x80, 0x87, 0x89): d += 1
            elif op in (0x81, 0x88, 0x8a) or op in (0, 1, 2, 3, 4, 7, 8, 9): d -= 1
            elif op == 10: d -= 2
            elif op == 0x86: d -= o[1] // 4
            elif op in (0x82, 0x8b, 0x8c) and o[2] is not None: d += (o[2] >> 7) - (o[2] & 0x7f) // 4
            after = [] if op == 0x85 else [o[1]] if op == 0x83 and not cond else [o[1], nxt] if op == 0x83 else [nxt]
            for a in after:
                depth.setdefault(a, d); todo.append(a)
        return ins, depth

    def nodes(self, entry):
        """A flat list: ('s', text), ('c', condition, target), ('j', target), ('r', value), each with its address."""
        ins, depth = self.flow(entry)
        targets = {o[1] for _, _, op, o in ins.values() if op == 0x83}
        out, stack, flags = [], [], ('?', '?')
        emit = lambda *node: out.append((pc,) + node)
        def pop(): return stack.pop() if stack else '?'
        def flush():
            for k, v in enumerate(stack):
                if v != f't{k}': emit('s', f't{k} = {v}'); stack[k] = f't{k}'
        def place(o):
            mode, value, _, = o
            index = pop() if mode in (2, 4, 6) else None
            if mode in (0, 9, 10): return str(value - (1 << 32) if value >= 1 << 31 else value)
            if mode == 7: return 'result'
            if mode == 11: return EXT[value] if value < len(EXT) else f'ext{value}'
            name = f'arg{value // 4}' if mode in (1, 2) else f'loc{value // 4}' if mode in (3, 4) else f'v{value:x}'
            if index is None: return name
            word = re.fullmatch(r'\((.+) \* 4\)', index)
            return f'{name}[{word[1]}]' if word else f'{name}{{{index}}}'
        for pc in sorted(ins):
            nxt, cond, op, o = ins[pc]
            if pc in targets or (stack == [] and depth[pc]):
                if out and out[-1][1] not in ('j', 'r'): flush()
                stack[:] = [f't{k}' for k in range(depth[pc])]
            if op in (0x80, 0x87, 0x89): stack.append(place(o))
            elif op in (0x81, 0x88, 0x8a):
                where = place(o); what = pop(); emit('s', f'{where} = {what}')
            elif op in (0x82, 0x8b, 0x8c):
                fn = place((o[0], o[1], None)); flag = o[2] or 0
                args = [pop() for _ in range((flag & 0x7f) // 4)]
                text = self.call(fn, o, args)
                if flag & 0x80: stack.append(text if text is not None else '?')
                elif text: emit('s', text)
            elif op == 0x83:
                flush()
                if cond: emit('c', (flags[0], CONDS[cond], flags[1]), o[1])
                elif o[1] != nxt: emit('j', o[1])
            elif op == 0x85: emit('r', pop() if stack else None); stack.clear()
            elif op == 0x86:
                for _ in range(o[1] // 4):
                    v = pop()
                    if '(' in v: emit('s', v)
            elif op == 10: top, under = pop(), pop(); flags = (under, top)
            elif op == 5: stack.append(f'-{pop()}')
            elif op == 6: stack.append(f'~{pop()}')
            elif op < 10:
                top, under = pop(), pop(); stack.append(f'({under} {dict(zip((0, 1, 2, 3, 4, 7, 8, 9), "+-*%/&|^"))[op]} {top})')
        return out

    def call(self, fn, o, args):
        if o[0] == 11:
            if fn == 'GotoCardID': return f'goto card {args[0]}'
            if fn == 'GotoStack':
                where = AGES[int(args[0])] if args[0].isdigit() and int(args[0]) < len(AGES) else args[0]
                return f'LINK to {where}, card {args[1]}'
            if fn in NOISE and not VERBOSE and not (o[2] or 0) & 0x80: return ''
            if fn == 'TriggerEvent': return f'trigger(object {args[0]}, {EVENTS[int(args[1])] if args[1].isdigit() else args[1]})'
            return f'{fn}({", ".join(args)})'
        if o[0] != 9: return f'call [{fn}]({", ".join(args)})'
        body = self.function(o[1])
        if not body: return ''
        if len(body) == 1 and body[0][0] in ('s', 'r') and body[0][1] is not None and 'loc' not in body[0][1]:     # one line: put it here
            return re.sub(r'arg(\d)', lambda m: args[int(m[1])] if int(m[1]) < len(args) else m[0], body[0][1])
        return f'f{o[1]:x}({", ".join(args)})'

    def function(self, entry):
        """The body as a tree: ('s', text), ('r', value), ('if', condition, then, else), ('goto', label), ('label', name)."""
        if entry not in self.memo:
            self.memo[entry] = []                                                          # stops recursion
            self.memo[entry] = trim(tidy(structure(self.nodes(entry))))
        return self.memo[entry]

    def used(self, body):
        """Functions still called by name in a body."""
        return {int(x, 16) for x in re.findall(r'\bf([0-9a-f]+)\(', repr(body))}

def blocks(flat):
    """The flat list cut into basic blocks {start: [lines, end]}; end = ('j', to), ('c', condition, if_true, if_false) or ('r', value)."""
    at = [n[0] for n in flat]
    first = lambda address: bisect_left(at, address)                                       # the first node at or after it
    cuts = sorted({0} | {first(n[-1]) for n in flat if n[1] in ('j', 'c')} | {k + 1 for k, n in enumerate(flat) if n[1] in ('j', 'c', 'r')})
    out = {}
    for start, stop in zip(cuts, cuts[1:] + [len(flat) + 1]):
        lines, last = [(n[1], n[2]) for n in flat[start:stop] if n[1] == 's'], flat[stop - 1] if start < stop <= len(flat) else None
        if start >= len(flat): out[start] = [[], ('r', None)]
        elif last and last[1] == 'j': out[start] = [lines, ('j', first(last[2]))]
        elif last and last[1] == 'c': out[start] = [lines, ('c', last[2], first(last[3]), stop)]
        elif last and last[1] == 'r': out[start] = [lines, ('r', last[2])]
        else: out[start] = [lines, ('j', stop) if stop <= len(flat) else ('r', None)]
    return out

def successors(end): return [] if end[0] == 'r' else [end[1]] if end[0] == 'j' else [end[2], end[3]]

def negate(c):
    """A condition is (left, operator, right) with texts, or ('and' | 'or', condition, condition)."""
    if c[0] in ('and', 'or'): return ('or' if c[0] == 'and' else 'and', negate(c[1]), negate(c[2]))
    return (c[0], NOT[c[1]], c[2])

def words(c, inside=None):
    if c[0] in ('and', 'or'):
        text = f'{words(c[1], c[0])} {c[0]} {words(c[2], c[0])}'
        return f'({text})' if inside and inside != c[0] else text
    return ' '.join(c)

def simplify(cfg):
    """Empty jumps are skipped, and two tests that share a way out become one (`and`, `or`)."""
    while True:
        def real(k, seen=()):
            lines, end = cfg[k]
            return real(end[1], seen + (k,)) if not lines and end[0] == 'j' and k not in seen else k
        for block in cfg.values():
            end = block[1]
            if end[0] == 'j': block[1] = ('j', real(end[1]))
            elif end[0] == 'c':
                a, b = real(end[2]), real(end[3]); block[1] = ('c', end[1], a, b) if a != b else ('j', a)
        entry = real(0); alive, todo = set(), [entry]
        while todo:
            k = todo.pop()
            if k not in alive: alive.add(k); todo += successors(cfg[k][1])
        preds = {k: sum(k in successors(cfg[p][1]) for p in alive) for k in alive}
        for k in sorted(alive):
            end = cfg[k][1]
            if end[0] != 'c': continue
            _, c, yes, no = end
            for inner, other, taken in ((yes, no, True), (no, yes, False)):
                lines, e = cfg[inner]
                if lines or e[0] != 'c' or preds[inner] != 1 or other not in (e[2], e[3]): continue
                first = c if taken else negate(c)                                          # the way to `inner`
                if e[3] == other: cfg[k][1] = ('c', ('and', first, e[1]), e[2], other)
                else: cfg[k][1] = ('c', ('or', negate(first), e[1]), e[2], e[3])
                break
            else: continue
            break
        else: return entry, {k: cfg[k] for k in alive}

def structure(flat):
    """A tree of if/else from the blocks: the two ways of a test meet at its first common successor; a jump into code already written
    stays a goto."""
    entry, cfg = simplify(blocks(flat)); EXIT = -1
    after = {k: set(cfg) | {EXIT} for k in cfg}; after[EXIT] = {EXIT}                       # post-dominators
    changed = True
    while changed:
        changed = False
        for k in sorted(cfg, reverse=True):
            new = set.intersection(*(after[n] for n in successors(cfg[k][1]) or [EXIT])) | {k}
            if new != after[k]: after[k] = new; changed = True
    join = lambda k: max(after[k] - {k}, key=lambda n: len(after[n]), default=EXIT)
    written = set()
    def walk(k, stop):
        out = []
        while k != stop and k != EXIT:
            lines, end = cfg[k]
            if k in written:
                if end[0] == 'r' and not lines: return out + [('r', end[1])]
                return out + [('goto', f'L{k}')]
            written.add(k); out.append(('label', f'L{k}')); out += lines
            if end[0] == 'r': return out + [('r', end[1])]
            if end[0] == 'j': k = end[1]; continue
            meet = join(k); cond, yes, no = end[1], walk(end[2], meet), walk(end[3], meet)
            if not yes: cond, yes, no = negate(cond), no, []
            out.append(('if', cond, yes, no)); k = meet
        return out
    tree = walk(entry, EXIT)
    wanted = set(re.findall(r"'goto', '(L\d+)'", repr(tree)))
    def prune(body):
        return [('if', n[1], prune(n[2]), prune(n[3])) if n[0] == 'if' else n for n in body if n[0] != 'label' or n[1] in wanted]
    return prune(tree)

def tidy(body):
    """`if c: t0 = 1 else: t0 = 0` is a value; a value used by the next line moves into it."""
    out = []
    for node in body:
        if node[0] == 'if':
            cond, yes, no = node[1], tidy(node[2]), tidy(node[3])
            if len(yes) == len(no) == 1 and yes[0][0] == no[0][0] == 's':
                a, b = (re.fullmatch(r'(t\d) = ([01])', n[1]) for n in (yes[0], no[0]))
                if a and b and a[1] == b[1] and a[2] != b[2]:
                    out.append(('s', f'{a[1]} = [{words(cond if a[2] == "1" else negate(cond))}]')); continue
            if not yes and no: cond, yes, no = negate(cond), no, []
            node = ('if', cond, yes, no)
            if not yes and not no: continue
        if node[0] == 's' and not node[1]: continue
        if out and out[-1][0] == 's' and node[0] in ('s', 'r', 'if') and node[1] is not None:
            m = re.fullmatch(r'(t\d) = (.*)', out[-1][1])
            if m:
                text, count = substitute(node[1], m[1], m[2])
                if count == 1: out.pop(); node = (node[0], text) + node[2:]
        out.append(node)
    return out

def substitute(x, temp, value):
    """`value` for `temp` in a line or a condition, and how often; a yes/no value [c] compared with 0 or 1 becomes c."""
    if isinstance(x, str): return re.subn(rf'\b{temp}\b', lambda _: value, x)
    if x[0] in ('and', 'or'):
        (a, m), (b, n) = substitute(x[1], temp, value), substitute(x[2], temp, value)
        return (x[0], a, b), m + n
    left, op, right = x
    if left == temp and value[:1] == '[' and op in ('==', '!=') and right in ('0', '1'):
        return (value[1:-1] if (op == '==') == (right == '1') else f'not ({value[1:-1]})', '', ''), 1
    (a, m), (b, n) = substitute(left, temp, value), substitute(right, temp, value)
    return (a, op, b), m + n

def trim(body):
    """A `return` with no value says nothing at the end of a body."""
    while body and body[-1] == ('r', None): body = body[:-1]
    if body and body[-1][0] == 'if':
        kind, cond, yes, no = body[-1]; yes, no = trim(yes), trim(no)
        if not yes and no: cond, yes, no = negate(cond), no, []
        body = body[:-1] + ([(kind, cond, yes, no)] if yes or no else [])
    return body

def show(body, pad):
    lines = []
    for node in body:
        if node[0] == 's': lines.append(pad + node[1].replace('[', '(', 1).replace(']', ')') if re.match(r't\d = \[', node[1]) else pad + node[1])
        elif node[0] == 'r': lines.append(pad + ('return' if node[1] is None else f'return {node[1]}'))
        elif node[0] == 'goto': lines.append(pad + f'goto {node[1]}')
        elif node[0] == 'label': lines.append(pad[:-2] + f'{node[1]}:')
        else:
            lines.append(pad + f'if {words(node[1]).strip()}:'); lines += show(node[2], pad + '    ')
            if node[3]: lines.append(pad + 'else:'); lines += show(node[3], pad + '    ')
    return lines

def handlers(module, record, pad, called):
    lines = []
    for event, address in sorted(record['on'].items()):
        body = module.function(address)
        if not body: continue
        called |= module.used(body)
        text = show(body, pad + '    ')
        name = EVENTS[event]
        lines += [f'{pad}{name}: {text[0].strip()}'] if len(text) == 1 else [f'{pad}{name}:'] + text
    return lines

def card_report(module, ident):
    card = module.card(ident)
    if not card: raise SystemExit(f'no card {ident} in this script')
    called, lines = set(), [f'card {ident} (background {card["parent"]})']
    lines += handlers(module, card, '  ', called)
    for n, button in enumerate(module.buttons_of(ident), 1):
        x, y, w, h = button['rect']; cx, cy = module.click_point(button)
        lines.append(f'  hotspot {n} (id {button["id"]}): {x},{y} {w}x{h}, click {cx},{cy}')
        lines += handlers(module, button, '    ', called)
    return '\n'.join(lines + functions(module, called))

def functions(module, called):
    lines, done = [], set()
    while called - done:
        address = min(called - done); done.add(address); body = module.function(address); called |= module.used(body)
        lines += [f'  f{address:x}:'] + show(body, '      ')
    return lines

def background_report(module):
    """What runs on every card of the script: timers, what happens on leaving or entering a card."""
    called, lines = set(), []
    for back in module.backs:
        lines += [f'background {back["id"]}'] + handlers(module, back, '  ', called)
    return '\n'.join(lines + functions(module, called))

def exits(module, ident):
    """(card reached, click point, condition or '') for every hotspot of a card that can go somewhere."""
    def walk(body, conds, seen):
        for node in body:
            if node[0] == 'if':
                yield from walk(node[2], conds + [words(node[1], 'and').strip()], seen)
                yield from walk(node[3], conds + [words(negate(node[1]), 'and').strip()] if node[1][1] in NOT or node[1][0] in ('and', 'or')
                                else conds + [f'not ({words(node[1]).strip()})'], seen); continue
            if node[0] not in ('s', 'r') or node[1] is None: continue
            for m in re.finditer(r'goto card (\d+)|LINK to (\w+), card (\d+)', node[1]):
                yield (int(m[1] or m[3]), m[2], ' and '.join(conds))
            for x in re.findall(r'\bf([0-9a-f]+)\(', node[1]):
                if x not in seen: yield from walk(module.function(int(x, 16)), conds, seen | {x})
    for button in module.buttons_of(ident):
        for event in (2, 3, 4):
            if event in button['on']:
                for target, age, cond in walk(module.function(button['on'][event]), [], set()):
                    yield target, age, module.click_point(button), cond

def path(module, start, goal):
    came, queue = {start: None}, [start]
    for here in queue:
        for target, age, point, cond in exits(module, here):
            if target in came or (age and target != goal) or 'va82 != 0' in cond: continue   # va82: the quick-move toggle, off by default
            came[target] = (here, point, cond); queue.append(target)
    if goal not in came: return f'no click path from {start} to {goal}'
    steps = []
    while came[goal]:
        here, point, cond = came[goal]; steps.append(f'{here} -> ({point[0]}, {point[1]}) -> {goal}' + (f'   if {cond}' if cond else ''))
        goal = here
    return '\n'.join(reversed(steps))

def load(source, age):
    blob = open(source, 'rb').read(4)
    if blob == b'EDOC': return Module(open(source, 'rb').read())
    from psxfile import Disc
    disc = Disc(source); want = f'{age}.out'
    for name, lba, size, _ in disc.files():
        if name.split('/')[-1].lower() == want: return Module(disc.read(lba, size))
    raise SystemExit(f'no {want} on this disc')

def main():
    global VERBOSE
    argv = sys.argv[1:]; age, route = 'mystis', None
    if '--all' in argv: argv.remove('--all'); VERBOSE = True
    if '--age' in argv: i = argv.index('--age'); age = argv[i + 1].lower(); del argv[i:i + 2]
    if '--path' in argv: i = argv.index('--path'); route = int(argv[i + 1]), int(argv[i + 2]); del argv[i:i + 3]
    if not argv: raise SystemExit(__doc__)
    module = load(argv[0], age)
    if route: print(path(module, *route)); return
    if len(argv) == 1: print(' '.join(str(c['id']) for c in module.cards)); return
    for ident in argv[1:]: print(background_report(module) if ident == 'bg' else card_report(module, int(ident)))

if __name__ == '__main__': main()

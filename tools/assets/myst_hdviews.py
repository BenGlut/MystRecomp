#!/usr/bin/env python3
"""myst_hdviews.py: the HD views of Myst and the frames of its small animations, made on the player's computer from the player's disc. Python 3, standard library only.
Contains no game data.

    python3 myst_hdviews.py <Myst (Europe).cue or .bin> --out <folder of the pack> --tool <still_tool>

Every full view of the disc, and every frame of the animations short enough to be a thing moving inside a view, goes through "DualPass HD" (dualpass.py): Scale2x with a colour tolerance, then Real-ESRGAN, then its own
average colours back. still_tool.c does the reading and the finishing on all cores; Real-ESRGAN runs on the graphics card.
The pack is what the framework's gpu_still_hd reads: index.bin and img/NNNNN.jpg. A run that was stopped goes on where it was."""
import argparse, os, shutil, struct, subprocess, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dualpass as d

VERSION = 2             # raise it when the pictures change: the game then makes the pack again
SCALE, QUALITY = 4, 88  # size of a view (x the original 544 x 333) and JPEG quality
X, Y = 48, 72           # where a view sits in the game's 640 x 480 picture
BATCH = 48              # pictures between two points from which a stopped run goes on
FRAMES = 10000          # the first picture number of an animation frame: above every entry of the disc's list
STAMP = '; made by myst_hdviews.py version=%d scale=%d quality=%d\n' % (VERSION, SCALE, QUALITY)
VIEWS_ONLY = '; made by myst_hdviews.py version=1 scale=%d quality=%d\n' % (SCALE, QUALITY)   # 0.3.0 to 0.6.0: the same view pictures

def sectors(disc, lba, size):
    """the data of a file: 2048 bytes of each raw 2352-byte sector"""
    out = bytearray()
    for n in range((size + 2047) // 2048):
        disc.seek((lba + n) * 2352 + 24); out += disc.read(2048)
    if len(out) < size: raise ValueError('The disc image is too short.')
    return bytes(out[:size])

def open_disc(path):
    """-> (the .bin, {name: (sector, size)} of the files at the top of the disc)"""
    if path.lower().endswith('.cue'):
        with open(path, encoding='utf-8', errors='replace') as f:
            name = next((line.split('"')[1] for line in f if line.strip().upper().startswith('FILE') and '"' in line), None)
        if not name: raise ValueError('The .cue file names no .bin file.')
        path = os.path.join(os.path.dirname(os.path.abspath(path)), name)
    with open(path, 'rb') as disc:
        volume = sectors(disc, 16, 2048)
        if volume[1:6] != b'CD001': raise ValueError('This is not a raw PlayStation disc image (2352 bytes a sector).')
        top, size = struct.unpack_from('<I', volume, 156 + 2)[0], struct.unpack_from('<I', volume, 156 + 10)[0]
        table = sectors(disc, top, size); files = {}; at = 0
        while at < len(table):
            n = table[at]
            if not n: at = (at // 2048 + 1) * 2048; continue
            name = table[at + 33:at + 33 + table[at + 32]].decode('ascii', 'replace').split(';')[0]
            files[name] = struct.unpack_from('<I', table, at + 2)[0], struct.unpack_from('<I', table, at + 10)[0]; at += n
    if not all(n in files for n in ('SLES_002.18', 'MYSTG.PAK', 'MYSTG.IDX')): raise ValueError('This is not the European Myst disc (SLES-00218).')
    return path, files

def parallel(say, commands):
    """run the commands together -> their output lines; none outlives us"""
    running = [subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)) for c in commands]
    said = [b''] * len(running)
    def listen(i): said[i] = running[i].stdout.read()
    threads = [threading.Thread(target=listen, args=(i,), daemon=True) for i in range(len(running))]
    for t in threads: t.start()
    try:
        while any(p.poll() is None for p in running): say.check(); time.sleep(.05)
    finally:
        for p in running:
            if p.poll() is None: p.kill(); p.wait()
    for t in threads: t.join()
    for p, text in zip(running, said):
        if p.returncode: raise ValueError(d.last(p.returncode, text.decode(errors='replace')))
    return [line for text in said for line in text.decode(errors='replace').splitlines()]

def choose_card(a, say, tmp):
    """Real-ESRGAN and the graphics card that draws the test picture right -> (program, card)"""
    cache = a.ai_cache or os.path.join(a.out, 'tools')
    exe = d.find_ai(a.ai) if a.ai else d.get_ai(cache, say)
    if not exe: raise d.NoAI('Real-ESRGAN is not in ' + a.ai)
    found = [a.gpu] if a.gpu is not None else [n for n, _ in d.cards(exe, say, tmp)] or [None]
    for card in found:
        why = d.try_card(exe, card, say, tmp)
        if not why: return exe, card
    raise d.NoAI(why)

def write_index(out, pictures):
    """pictures: {(crc, words): (image, width, height, coded height, x, y, flags, ...)}; only the pictures that are there"""
    have = sorted((k, v) for k, v in pictures.items() if os.path.exists(os.path.join(out, 'img', '%05d.jpg' % v[0])))
    body = b''.join(struct.pack('<IIIHHHhhH', crc, words, *v[:7]) for (crc, words), v in have)
    with open(os.path.join(out, 'index.tmp'), 'wb') as f: f.write(b'STILHD01' + struct.pack('<II', len(have), SCALE) + body)
    os.replace(os.path.join(out, 'index.tmp'), os.path.join(out, 'index.bin'))
    return len(have)

def make(a, say):
    disc, files = open_disc(a.source); img = os.path.join(a.out, 'img'); work = os.path.join(a.out, 'work'); made = os.path.join(a.out, 'made.txt')
    old = open(made, encoding='utf-8').read() if os.path.exists(made) else ''
    if old not in (STAMP, VIEWS_ONLY):                # another version of the tool: its pictures are not ours
        shutil.rmtree(img, ignore_errors=True)
        if os.path.exists(os.path.join(a.out, 'index.bin')): os.remove(os.path.join(a.out, 'index.bin'))
    shutil.rmtree(work, ignore_errors=True); os.makedirs(img, exist_ok=True); os.makedirs(work)
    with open(made, 'w', encoding='utf-8') as f: f.write(STAMP)
    try:
        exe, idx = os.path.join(work, 'SLES_002.18'), os.path.join(work, 'MYSTG.IDX')
        with open(disc, 'rb') as f:
            for name, to in (('SLES_002.18', exe), ('MYSTG.IDX', idx)):
                with open(to, 'wb') as g: g.write(sectors(f, *files[name]))
        of_disc = [a.tool]; source = [disc, str(files['MYSTG.PAK'][0]), idx, exe]
        say(.01, 'Reading the views of your disc', True)
        pictures = {}                                   # key -> index entry, then what pass1 and finish are told
        for line in parallel(say, [of_disc + ['list'] + source]):
            entry, crc, words, h = line.split()
            pictures.setdefault((int(crc, 16), int(words)), (int(entry), 544, int(h), 336, X, Y, 0, entry, entry))
        if not pictures: raise ValueError('No view found on this disc.')
        views = len(pictures); image = FRAMES
        say(.015, 'Reading the small animations', True)
        for line in parallel(say, [of_disc + ['anim'] + source]):
            entry, sector, crc, words, w, h, ch = line.split(); key = int(crc, 16), int(words)
            if key not in pictures:
                pictures[key] = image, int(w), int(h), int(ch), 0, 0, 1, '%d:%s:%s' % (image, entry, sector), '%d:%s' % (image, w)
                image += 1
        todo = sorted(v for v in pictures.values() if not os.path.exists(os.path.join(img, '%05d.jpg' % v[0])))
        if a.limit: todo = todo[:a.limit]
        total = len(pictures); done = total - len(todo); damaged = []
        if todo:
            ai, card = choose_card(a, say, work)
            jobs = a.jobs; t0 = time.time()
            for start in range(0, len(todo), BATCH):
                batch = todo[start:start + BATCH]
                for name in ('src', 'big', 'orig'):
                    shutil.rmtree(os.path.join(work, name), ignore_errors=True); os.makedirs(os.path.join(work, name))
                share = [batch[i::jobs] for i in range(jobs) if batch[i::jobs]]
                left = (time.time() - t0) / max(start, 1) * (len(todo) - start)
                text = 'HD views: %d of %d' % (done, total) + (', about %d min left' % round(left / 60 + .5) if start else '')
                state = lambda: say(.02 + .97 * done / total, text)
                state()
                parallel(say, [of_disc + ['pass1'] + source + [work] + [v[7] for v in s] for s in share])
                code, err = d.ask_ai(ai, card, os.path.join(work, 'src'), os.path.join(work, 'big'), say, state)
                if d.LOST.decode() in err: raise d.NoAI('The graphics card stopped (Vulkan error -4). Start the game again to go on.')
                if code: raise d.NoAI('Real-ESRGAN failed: ' + d.last(code, err))
                said = parallel(say, [of_disc + ['finish', work, img, str(SCALE), str(QUALITY)] + [v[8] for v in s] for s in share])
                damaged += [int(line.split()[1]) for line in said if line.startswith('damaged ')]
                done += len(batch)
        say(.99, 'Writing the list of the views', True)
        write_index(a.out, pictures)
        there = [v[0] for v in pictures.values() if os.path.exists(os.path.join(img, '%05d.jpg' % v[0]))]
        text = '%d of %d views in HD' % (sum(i < FRAMES for i in there), views)
        text += ', %d of %d animation pictures' % (sum(i >= FRAMES for i in there), total - views)
        if damaged: text += ', %d left as they are (the graphics card damaged them)' % len(damaged)
        say(1, text, True)
        with open(os.path.join(a.out, 'status.txt'), 'w', encoding='utf-8') as f: f.write(text + '\n')
    finally:
        shutil.rmtree(work, ignore_errors=True)

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('source'); p.add_argument('--out', required=True); p.add_argument('--tool', required=True)
    p.add_argument('--ai', help='a folder that already holds Real-ESRGAN (default: downloaded once)')
    p.add_argument('--ai-cache', help='where the downloaded Real-ESRGAN is kept (default: <out>/tools)')
    p.add_argument('--gpu', type=int, help='graphics card: 0, 1, 2...')
    p.add_argument('--jobs', type=int, default=os.cpu_count() or 2)
    p.add_argument('--limit', type=int, help=argparse.SUPPRESS)          # tests: only so many views
    p.add_argument('--launcher', action='store_true', help=argparse.SUPPRESS)
    a = p.parse_args(); a.out = os.path.abspath(a.out); a.tool = os.path.abspath(a.tool); say = d.Report(a.launcher)
    try: make(a, say)
    except KeyboardInterrupt: sys.exit('stopped')
    except (OSError, ValueError, d.NoAI) as e: sys.exit(str(e))

if __name__ == '__main__': main()

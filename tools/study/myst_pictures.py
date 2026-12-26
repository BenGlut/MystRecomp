#!/usr/bin/env python3
"""myst_pictures.py <disc.cue> [out.json]: which files of the disc hold pictures (rule C29: every file, the programs and each language).
Looks for picture headers (RW24, SRLE, !RMN, !SMN, TIM), movie sectors in the .STR files, and whether a file is plain text. It prints counts
only, never game data. A picture without a header is NOT seen here: that half of the check takes the textures drawn in the running game and
searches every file for their bytes."""
import collections, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psxfile import Disc

MAGIC = (b'RW24', b'SRLE', b'!RMN', b'!SMN')

def tims(b):
    """TIM pictures at aligned offsets whose block length agrees with their rectangle (strict: no chance hits)."""
    n = 0; i = b.find(b'\x10\0\0\0')
    while i >= 0:
        if i % 4 == 0 and i + 20 <= len(b):
            flags, length = struct.unpack_from('<II', b, i + 4)
            if flags in (0, 1, 2, 3, 8, 9) and 16 <= length <= len(b) - i - 8:
                x, y, w, h = struct.unpack_from('<4H', b, i + 12)
                if x < 1024 and y < 512 and 0 < w <= 1024 and 0 < h <= 512 and length == 12 + w * h * 2: n += 1
        i = b.find(b'\x10\0\0\0', i + 1)
    return n

def look(b):
    found = {m.decode(): b.count(m) for m in MAGIC if m in b}
    if t := tims(b): found['TIM'] = t
    return found

def movie_frames(d, lba, size):
    """Frames of a .STR film: video sectors begin with the STR id 0x0160, type 0x8001."""
    n = 0; wh = collections.Counter()
    for i in range(size // 2048):
        s = d.raw(lba + i)
        if s[24:28] == b'\x60\x01\x01\x80' and struct.unpack_from('<H', s, 28)[0] == 0:
            n += 1; wh['%dx%d' % struct.unpack_from('<HH', s, 40)] += 1
    return n, dict(wh)

def main():
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    d = Disc(sys.argv[1]); files = list(d.files()); out = {}
    for path, lba, size, kind in files:
        if path.endswith('.STR'):
            n, wh = movie_frames(d, lba, size); out[path] = dict(bytes=size, film_frames=n, sizes=wh); continue
        if path.endswith('.PAK'):
            idx = next(x for x in files if x[0] == path[:-4] + '.IDX'); table = d.read(idx[1], idx[2])
            kinds = collections.Counter(); inside = collections.Counter(); start = None
            for k in range(len(table) // 12):                               # offset, size, name hash
                off, sz, _ = struct.unpack_from('<III', table, k * 12)
                b = d.read(lba + off // 2048, off % 2048 + sz)[off % 2048:]
                head = b[:4].decode() if b[:4] in MAGIC else ('zero' if b[:4] == b'\0\0\0\0' else 'other')
                kinds[head] += 1; t = tims(b)
                if t: inside[f'TIM in {head}'] += t
            out[path] = dict(bytes=size, entries=sum(kinds.values()), kinds=dict(kinds), inside=dict(inside)); continue
        b = d.read(lba, size); text = sum(c >= 32 or c in (9, 10, 13) for c in b) / max(1, len(b))
        out[path] = dict(bytes=size, found=look(b), text_share=round(text, 3))
    for path, v in out.items(): print(f'{path:14} {json.dumps(v)}')
    pics = [p for p, v in out.items() if v.get('film_frames') or v.get('entries') or v.get('found')]
    print(f'files looked at: {len(out)}; with a picture header or film frames: {len(pics)}: {" ".join(pics)}')
    if len(sys.argv) > 2: json.dump(out, open(sys.argv[2], 'w'), indent=1)

if __name__ == '__main__': main()

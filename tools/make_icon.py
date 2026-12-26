#!/usr/bin/env python3
"""make_icon.py: draws this project's own icon (an open book with an island on its right page) into assets/psxrecomp.png and .ico,
the names the build reads. Drawn here, shape by shape: no picture of the game is used. Needs nothing but Python."""
import os, struct, zlib

N = 1024
img = [bytearray(4 * N) for _ in range(N)]

def mix(a, b, t): return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

def fill(points, colour, to=None):
    """Fill a polygon; with `to`, shade from colour at its top to `to` at its bottom."""
    top, bottom = min(y for _, y in points), max(y for _, y in points)
    for y in range(int(top), int(bottom)):
        xs = sorted(x0 + (y + 0.5 - y0) * (x1 - x0) / (y1 - y0) for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1])
                    if (y0 <= y + 0.5) != (y1 <= y + 0.5))
        c = bytes((*(mix(colour, to, (y - top) / (bottom - top)) if to else colour), 255))
        for a, b in zip(xs[::2], xs[1::2]):
            a, b = max(0, round(a)), min(N, round(b))
            img[y][4 * a:4 * b] = c * (b - a)

def rounded(radius):
    import math
    arc = lambda cx, cy, a0: [(cx + radius * math.cos(math.radians(a0 + k * 6)), cy + radius * math.sin(math.radians(a0 + k * 6))) for k in range(16)]
    r = radius
    return arc(r, r, 180) + arc(N - r, r, 270) + arc(N - r, N - r, 0) + arc(r, N - r, 90)

fill(rounded(200), (34, 46, 80), to=(12, 17, 32))
fill([(116, 290), (512, 362), (908, 290), (908, 778), (512, 872), (116, 778)], (112, 68, 38), to=(78, 46, 26))   # the cover
fill([(150, 290), (500, 356), (500, 826), (150, 744)], (240, 232, 210), to=(214, 203, 176))                      # left page
fill([(524, 356), (874, 290), (874, 744), (524, 826)], (244, 237, 216), to=(218, 208, 182))                      # right page
for k in range(7):                                                                                               # lines of writing
    y = 400 + 48 * k
    fill([(196, y), (448 - (90 if k == 6 else 0), y + 47 - (16 if k == 6 else 0)), (448 - (90 if k == 6 else 0), y + 63 - (16 if k == 6 else 0)), (196, y + 16)], (150, 135, 108))
fill([(566, 412), (832, 366), (832, 640), (566, 690)], (60, 40, 26))                                             # the window's frame
fill([(580, 424), (818, 383), (818, 627), (580, 672)], (112, 170, 214), to=(214, 232, 236))                      # sky
fill([(580, 585), (818, 543), (818, 627), (580, 672)], (44, 112, 140), to=(24, 70, 96))                          # sea
fill([(596, 600), (640, 560), (688, 548), (736, 522), (790, 540), (806, 566), (760, 590), (680, 608)], (36, 58, 44))   # island
fill([(668, 556), (690, 452), (712, 552)], (28, 46, 36))                                                         # a tall pine
fill([(742, 540), (744, 486), (766, 481), (768, 534)], (28, 46, 36))                                             # a tower
fill([(736, 488), (754, 462), (774, 482)], (28, 46, 36))

def png(size):
    k = N // size; rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            r = g = b = a = 0
            for j in range(k):
                p = img[y * k + j][4 * x * k:4 * (x + 1) * k]
                r += sum(p[0::4]); g += sum(p[1::4]); b += sum(p[2::4]); a += sum(p[3::4])
            row += bytes((r * 255 // a, g * 255 // a, b * 255 // a, a // (k * k))) if a else bytes(4)
        rows.append(bytes(row))
    def chunk(kind, data): return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b'')

assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
sizes = (16, 32, 64, 128, 256); parts = [png(s) for s in sizes]
with open(os.path.join(assets, 'psxrecomp.png'), 'wb') as f: f.write(parts[-1])
with open(os.path.join(assets, 'psxrecomp.ico'), 'wb') as f:
    f.write(struct.pack('<HHH', 0, 1, len(sizes))); at = 6 + 16 * len(sizes)
    for s, p in zip(sizes, parts):
        f.write(struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(p), at)); at += len(p)
    f.write(b''.join(parts))
print('assets/psxrecomp.png and .ico written')

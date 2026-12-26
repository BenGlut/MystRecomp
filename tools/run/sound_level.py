#!/usr/bin/env python3
"""sound_level.py <original.wav> <recorded.wav>...: is the sound of a disc film in what the game played, and how loud against the disc?
The loudness of each tenth of a second is compared: the place where the original's curve fits the record best, how well it fits
(1.00 = the same curve) and the level there against the original, in dB. original.wav: the film's sound decoded from the disc (ffmpeg -f psxstr)."""
import array, math, sys, wave

def curve(path):
    with wave.open(path) as w:
        if w.getsampwidth() != 2: raise SystemExit(f'{path}: not 16-bit')
        rate, ch = w.getframerate(), w.getnchannels(); data = array.array('h', w.readframes(w.getnframes()))
    n = rate // 10 * ch
    return [math.sqrt(sum(v * v for v in data[i:i + n]) / n) for i in range(0, len(data) - n + 1, n)]

def fit(a, b):
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    d = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / d if d else 0.0

def rms(c): return math.sqrt(sum(x * x for x in c) / len(c))
def db(x): return 20 * math.log10(x / 32768) if x else -99.0

original = curve(sys.argv[1])
print(f'{sys.argv[1]}: {len(original) / 10:.1f} s, {db(rms(original)):.1f} dB full scale')
for path in sys.argv[2:]:
    c = curve(path); want = original
    if len(c) < len(want): want = original[:len(c)]
    best = max(range(len(c) - len(want) + 1), key=lambda k: fit(want, c[k:k + len(want)]))
    part = c[best:best + len(want)]
    print(f'{path}: found at {best / 10:.1f} s over {len(want) / 10:.1f} s, fit {fit(want, part):.2f}, {db(rms(part)):.1f} dB, '
          f'{20 * math.log10(rms(part) / rms(want)):+.1f} dB against the disc; whole record {db(rms(c)):.1f} dB')

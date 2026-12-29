/* still_tool.c: the fast half of the HD views (tools/assets/myst_hdviews.py drives it). Built with the game; contains no game data.
 *
 * The views of Myst are !RMN pictures in MYSTG.PAK: magic, width, height, coded width, coded height, then a compressed frame,
 * macroblocks column by column. They are unpacked by the game's own routine, run here from the player's disc: that unpacker is not the
 * textbook one (it drops some codes and nudges the quant scale), and only its words give the picture the console shows. A small MIPS I
 * interpreter runs two functions of SLES_002.18: the one that builds its table (0x8003EF40) and the unpacker (0x8003F21C). The picture
 * maths after that are the engine's (runtime/src/mdec.c, from Beetle), so that the bytes are the ones on screen.
 *
 *   still_tool list   <disc.bin> <PAK sector> <MYSTG.IDX> <SLES_002.18>                 one line a full view: entry crc words height
 *   still_tool anim   <disc.bin> <PAK sector> <MYSTG.IDX> <SLES_002.18>                 one line a frame of a small animation:
 *                                                                                      entry sector crc words width height coded-height
 *   still_tool pass1  <disc.bin> <PAK sector> <MYSTG.IDX> <SLES_002.18> <work> <view>...    work/orig/N.rgb and work/src/N.png
 *   still_tool finish <work> <out> <scale> <quality> <picture>...                        work/big/N.png -> out/N.jpg
 *
 * A view is its entry number N. A frame of an animation is N:entry:sector for pass1 and N:width for finish.
 *
 * The animations are !SMN streams in the same file: one !RMN frame every few sectors, sound in between. Those of ANIM_FRAMES
 * frames or fewer are the small moving things inside a view (a door, a lever, water); the longer ones are films and stay as they are.
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define STB_IMAGE_IMPLEMENTATION
#define STBI_ONLY_PNG
#include "stb_image.h"
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "stb_image_write.h"

#define VW 544                  /* a full view as the game shows it */
#define PAD 8                   /* border repeated around it for the two passes (dualpass.PAD) */
#define ANIM_FRAMES 200         /* a longer stream is a film */
#define ANIM_SECTORS 60         /* more than one frame ever takes */

static void die(const char *what, const char *which) { fprintf(stderr, "%s %s\n", what, which); exit(1); }
static void *room(size_t n) { void *p = malloc(n ? n : 1); if (!p) die("out of memory", ""); return p; }

/* ---- the game's unpacker ------------------------------------------------ */
#define RAM_MASK 0x1FFFFF
static uint8_t ram[0x200000];
static uint32_t rd32(uint32_t a) { uint8_t *p = ram + (a & RAM_MASK & ~3u); return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }
static uint32_t rd16(uint32_t a) { uint8_t *p = ram + (a & RAM_MASK & ~1u); return p[0] | p[1] << 8; }
static void wr16(uint32_t a, uint32_t v) { uint8_t *p = ram + (a & RAM_MASK & ~1u); p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void wr32(uint32_t a, uint32_t v) { wr16(a & ~3u, v); wr16((a & ~3u) + 2, v >> 16); }

static void call(uint32_t at, uint32_t a0, uint32_t a1) {
    uint32_t R[32] = {0}, pc = at, npc = at + 4;
    R[4] = a0; R[5] = a1; R[29] = 0x801F0000u;
    for (long steps = 0; pc; steps++) {
        if (steps > 100000000) die("the game's routine does not return", "");
        uint32_t i = rd32(pc), op = i >> 26, rs = i >> 21 & 31, rt = i >> 16 & 31, rd = i >> 11 & 31, sa = i >> 6 & 31, fn = i & 63;
        uint32_t imm = i & 0xFFFF, se = (uint32_t)(int32_t)(int16_t)imm, ea = R[rs] + se, next = npc + 4, to = npc + (se << 2);
        switch (op) {
        case 0:
            switch (fn) {
            case 0: R[rd] = R[rt] << sa; break;
            case 2: R[rd] = R[rt] >> sa; break;
            case 3: R[rd] = (uint32_t)((int32_t)R[rt] >> sa); break;
            case 4: R[rd] = R[rt] << (R[rs] & 31); break;
            case 6: R[rd] = R[rt] >> (R[rs] & 31); break;
            case 7: R[rd] = (uint32_t)((int32_t)R[rt] >> (R[rs] & 31)); break;
            case 8: next = R[rs]; break;
            case 9: next = R[rs]; R[rd] = npc + 4; break;
            case 32: case 33: R[rd] = R[rs] + R[rt]; break;
            case 34: case 35: R[rd] = R[rs] - R[rt]; break;
            case 36: R[rd] = R[rs] & R[rt]; break;
            case 37: R[rd] = R[rs] | R[rt]; break;
            case 38: R[rd] = R[rs] ^ R[rt]; break;
            case 39: R[rd] = ~(R[rs] | R[rt]); break;
            case 42: R[rd] = (int32_t)R[rs] < (int32_t)R[rt]; break;
            case 43: R[rd] = R[rs] < R[rt]; break;
            default: goto unknown;
            }
            break;
        case 1: if (rt > 1) goto unknown; if (((int32_t)R[rs] < 0) == (rt == 0)) next = to; break;
        case 2: next = (npc & 0xF0000000u) | (i & 0x3FFFFFF) << 2; break;
        case 3: R[31] = npc + 4; next = (npc & 0xF0000000u) | (i & 0x3FFFFFF) << 2; break;
        case 4: if (R[rs] == R[rt]) next = to; break;
        case 5: if (R[rs] != R[rt]) next = to; break;
        case 6: if ((int32_t)R[rs] <= 0) next = to; break;
        case 7: if ((int32_t)R[rs] > 0) next = to; break;
        case 8: case 9: R[rt] = R[rs] + se; break;
        case 10: R[rt] = (int32_t)R[rs] < (int32_t)se; break;
        case 11: R[rt] = R[rs] < se; break;
        case 12: R[rt] = R[rs] & imm; break;
        case 13: R[rt] = R[rs] | imm; break;
        case 14: R[rt] = R[rs] ^ imm; break;
        case 15: R[rt] = imm << 16; break;
        case 32: R[rt] = (uint32_t)(int32_t)(int8_t)ram[ea & RAM_MASK]; break;
        case 33: R[rt] = (uint32_t)(int32_t)(int16_t)rd16(ea); break;
        case 35: R[rt] = rd32(ea); break;
        case 36: R[rt] = ram[ea & RAM_MASK]; break;
        case 37: R[rt] = rd16(ea); break;
        case 40: ram[ea & RAM_MASK] = (uint8_t)R[rt]; break;
        case 41: wr16(ea, R[rt]); break;
        case 43: wr32(ea, R[rt]); break;
        default: goto unknown;
        }
        R[0] = 0; pc = npc; npc = next;
        continue;
    unknown:
        die("the game's routine uses an instruction this tool does not know: is this the PAL disc (SLES-00218)?", "");
    }
}

#define UNPACK_IN  0x80100000u
#define UNPACK_OUT 0x80140000u
static uint8_t *whole_file(const char *path, size_t *size) {
    FILE *f = fopen(path, "rb");
    if (!f) die("cannot read", path);
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *p = room((size_t)n);
    if (n < 0 || fread(p, 1, (size_t)n, f) != (size_t)n) die("cannot read", path);
    fclose(f);
    *size = (size_t)n;
    return p;
}

static void load_program(const char *path) {
    size_t n;
    uint8_t *exe = whole_file(path, &n);
    if (n < 2048 || memcmp(exe, "PS-X EXE", 8)) die("not a program:", path);
    uint32_t at = exe[0x18] | exe[0x19] << 8 | exe[0x1A] << 16 | (uint32_t)exe[0x1B] << 24;
    if ((at & RAM_MASK) + (n - 2048) > sizeof ram) die("not the game's program:", path);
    memcpy(ram + (at & RAM_MASK), exe + 2048, n - 2048);
    free(exe);
    call(0x8003EF40u, 0x8005E9E0u, 8192);
    call(0x8003EF40u, 0x8006E9E0u, 512);
}

/* ---- the engine's picture maths ----------------------------------------- */
static const uint8_t QUANT[64] = {
    2,16,16,19,16,19,22,22,22,22,22,22,26,24,26,27,27,27,26,26,26,26,27,27,27,29,29,29,34,34,34,29,
    29,29,27,27,29,29,32,32,34,34,37,38,37,35,35,34,35,38,38,40,40,40,48,48,46,46,56,56,58,69,69,83};
static const uint8_t ZIGZAG[64] = {
    0x00,0x08,0x01,0x02,0x09,0x10,0x18,0x11,0x0a,0x03,0x04,0x0b,0x12,0x19,0x20,0x28,
    0x21,0x1a,0x13,0x0c,0x05,0x06,0x0d,0x14,0x1b,0x22,0x29,0x30,0x38,0x31,0x2a,0x23,
    0x1c,0x15,0x0e,0x07,0x0f,0x16,0x1d,0x24,0x2b,0x32,0x39,0x3a,0x33,0x2c,0x25,0x1e,
    0x17,0x1f,0x26,0x2d,0x34,0x3b,0x3c,0x35,0x2e,0x27,0x2f,0x36,0x3d,0x3e,0x37,0x3f};
/* The console's default cosine table (the game loads it unchanged). */
static const int16_t COS[64] = {
    23170,23170,23170,23170,23170,23170,23170,23170,  32138,27245,18204,6392,-6393,-18205,-27246,-32139,
    30273,12539,-12540,-30274,-30274,-12540,12539,30273,  27245,-6393,-32139,-18205,18204,32138,6392,-27246,
    23170,-23171,-23171,23170,23170,-23171,-23171,23170,  18204,-32139,6392,27245,-27246,-6393,32138,-18205,
    12539,-30274,30273,-12540,-12540,30273,-30274,12539,  6392,-18205,27245,-32139,32138,-27246,18204,-6393};
static int16_t SC[64];

static int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
static int s10(unsigned v) { return (int)((v & 0x3FF) ^ 0x200) - 0x200; }
static int clamp9(int v) { v = (int)((unsigned)(v & 0x1FF) ^ 0x100) - 0x100; return clamp(v, -128, 127); }

static void idct(int16_t *block) {
    int16_t tmp[64];
    for (int col = 0; col < 8; col++)
        for (int x = 0; x < 8; x++) {
            int sum = 0;
            for (int u = 0; u < 8; u++) sum += block[col * 8 + u] * SC[x * 8 + u];
            tmp[x * 8 + col] = (int16_t)((sum + 0x4000) >> 15);
        }
    for (int col = 0; col < 8; col++)
        for (int x = 0; x < 8; x++) {
            int sum = 0;
            for (int u = 0; u < 8; u++) sum += tmp[col * 8 + u] * SC[x * 8 + u];
            block[col * 8 + x] = (int16_t)clamp9((sum + 0x4000) >> 15);
        }
}

/* One block from the MDEC words, dequantised as the engine does it (decode_rle_block). 0: nothing left. */
static int read_block(const uint16_t *in, size_t end, size_t *pos, int16_t *block) {
    memset(block, 0, 64 * sizeof *block);
    if (*pos >= end) return 0;
    unsigned word = in[(*pos)++];
    while (word == 0xFE00 && *pos < end) word = in[(*pos)++];
    if (word == 0xFE00) return 0;
    int qscale = word >> 10 & 63, ci = s10(word), tmp = ((ci * QUANT[0]) << 4) + (ci ? (ci < 0 ? 8 : -8) : 0);
    block[0] = (int16_t)clamp(tmp, -0x4000, 0x3FFF);
    for (unsigned k = 0; *pos < end && k < 63;) {
        word = in[(*pos)++];
        if (word == 0xFE00) break;
        k += (word >> 10 & 63) + 1;
        if (k >= 64) break;
        ci = s10(word);
        int q = qscale * QUANT[k];
        tmp = q ? (((ci * q) >> 3) << 4) + (ci ? (ci < 0 ? 8 : -8) : 0) : (ci * 2) << 4;
        block[ZIGZAG[k]] = (int16_t)clamp(tmp, -0x4000, 0x3FFF);
    }
    idct(block);
    return 1;
}

static void colour(uint8_t *out, int stride, const int16_t *cr, const int16_t *cb, int16_t y[4][64], int w, int h) {
    for (int py = 0; py < 16 && py < h; py++)
        for (int px = 0; px < 16 && px < w; px++) {
            int Y = y[(py >= 8 ? 2 : 0) + (px >= 8)][(px & 7) + (py & 7) * 8], c = (px >> 1) + (py >> 1) * 8;
            uint8_t *d = out + py * stride + px * 3;
            d[0] = (uint8_t)(clamp9(Y + ((359 * cr[c] + 0x80) >> 8)) ^ 0x80);
            d[1] = (uint8_t)(clamp9(Y + ((((-88 * cb[c]) & ~0x1F) + ((-183 * cr[c]) & ~0x07) + 0x80) >> 8)) ^ 0x80);
            d[2] = (uint8_t)(clamp9(Y + ((454 * cb[c] + 0x80) >> 8)) ^ 0x80);
        }
}

/* ---- the disc ------------------------------------------------------------ */
typedef struct {
    FILE *disc;
    long lba;
    uint8_t *idx;
    size_t count;
} Pak;

static void pak_read(Pak *p, uint32_t off, uint8_t *out, size_t n) {
    while (n) {
        long s = off / 2048, o = off % 2048;
        size_t k = (size_t)(2048 - o) < n ? (size_t)(2048 - o) : n;
        if (fseek(p->disc, (p->lba + s) * 2352 + 24 + o, SEEK_SET) || fread(out, 1, k, p->disc) != k) die("the disc image is too short", "");
        out += k; off += (uint32_t)k; n -= k;
    }
}

static void pak_open(Pak *p, char **argv) {
    p->disc = fopen(argv[0], "rb");
    if (!p->disc) die("cannot read", argv[0]);
    p->lba = atol(argv[1]);
    size_t n;
    p->idx = whole_file(argv[2], &n);
    p->count = n / 12;
    for (int i = 0; i < 64; i++) SC[((i & 7) << 3) | ((i >> 3) & 7)] = (int16_t)(COS[i] >> 3);
    load_program(argv[3]);
}

/* The entry, when it is a full view: its height, else 0. Two Italian pictures (Atrus's note to Catherine) say 543 dots wide, not 544:
 * they are stored and decoded as 544 x 336 like every view. */
static int view_height(Pak *p, size_t i, uint32_t *off, uint32_t *size) {
    memcpy(off, p->idx + i * 12, 4);
    memcpy(size, p->idx + i * 12 + 4, 4);
    if (*size < 24 || *size > UNPACK_OUT - UNPACK_IN) return 0;
    uint8_t head[12];
    pak_read(p, *off, head, 12);
    int w = head[4] | head[5] << 8, h = head[6] | head[7] << 8, cw = head[8] | head[9] << 8, ch = head[10] | head[11] << 8;
    return !memcmp(head, "!RMN", 4) && w >= VW - 1 && w <= VW && h >= 332 && h <= 336 && cw == VW && ch == 336 ? h : 0;
}

/* The words the game would send to the MDEC for this entry. */
static uint16_t words[0x20000];
static size_t unpack(Pak *p, uint32_t off, uint32_t size) {
    static uint8_t data[UNPACK_OUT - UNPACK_IN];
    pak_read(p, off, data, size);
    int magic = data[14] | data[15] << 8, version = data[18] | data[19] << 8;
    if (magic != 0x3800 || (version != 1 && version != 2)) return 0;
    memset(ram + (UNPACK_IN & RAM_MASK), 0, UNPACK_OUT - UNPACK_IN);
    memcpy(ram + (UNPACK_IN & RAM_MASK), data + 12, size - 12);
    call(0x8003F21Cu, UNPACK_IN, UNPACK_OUT);
    size_t count = rd16(UNPACK_OUT) * 2u;
    for (size_t i = 0; i < count; i++) words[i] = (uint16_t)rd16(UNPACK_OUT + 4 + (uint32_t)i * 2);
    return count;
}

static uint32_t crc32_of(const uint16_t *w, size_t n) {
    static uint32_t table[256];
    if (!table[1])
        for (uint32_t i = 0; i < 256; i++) {
            uint32_t c = i;
            for (int k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320u ^ (c >> 1) : c >> 1;
            table[i] = c;
        }
    uint32_t c = 0xFFFFFFFFu;
    for (size_t i = 0; i < n; i++) {
        c = table[(c ^ w[i]) & 255] ^ (c >> 8);
        c = table[(c ^ (w[i] >> 8)) & 255] ^ (c >> 8);
    }
    return c ^ 0xFFFFFFFFu;
}

/* VW x h x 3 from the words. 0 = done. */
static int picture(const uint16_t *in, size_t count, int h, uint8_t *rgb) {
    static int16_t blk[6][64];
    size_t pos = 0;
    for (int x = 0; x < VW; x += 16)
        for (int y = 0; y < 336; y += 16) {
            for (int i = 0; i < 6; i++)
                if (!read_block(in, count, &pos, blk[i])) return 1;
            if (y < h) colour(rgb + (y * VW + x) * 3, VW * 3, blk[0], blk[1], blk + 2, VW - x, h - y);
        }
    return 0;
}

/* ---- the small animations ----------------------------------------------- */
typedef struct { int w, h, cw, ch; uint32_t off, size; } Frame;

/* The frame that starts at `sector` of the stream at `off` (`sectors` long), when there is one there: its size in dots and in
 * whole macroblocks, and where its data lies (up to the next frame; sound sectors in between do no harm). */
static int frame_at(Pak *p, uint32_t off, uint32_t sectors, uint32_t sector, Frame *f) {
    uint8_t head[12], magic[4];
    if (sector >= sectors) return 0;
    pak_read(p, off + sector * 2048, head, 12);
    if (memcmp(head, "!RMN", 4)) return 0;
    uint32_t end = sector + 1;
    for (; end < sectors && end < sector + ANIM_SECTORS; end++) {
        pak_read(p, off + end * 2048, magic, 4);
        if (!memcmp(magic, "!RMN", 4)) break;
    }
    f->w = head[4] | head[5] << 8; f->h = head[6] | head[7] << 8; f->cw = head[8] | head[9] << 8; f->ch = head[10] | head[11] << 8;
    f->off = off + sector * 2048; f->size = (end - sector) * 2048;
    return f->w >= 16 && f->h >= 16 && f->cw >= f->w && f->cw <= VW && f->ch >= f->h && f->ch <= 336 && !(f->cw % 16) && !(f->ch % 16);
}

/* The sectors of the entry when it is a stream of pictures, else 0. */
static uint32_t stream_at(Pak *p, size_t i, uint32_t *off) {
    uint32_t size;
    uint8_t head[4];
    memcpy(off, p->idx + i * 12, 4);
    memcpy(&size, p->idx + i * 12 + 4, 4);
    if (*off % 2048 || size < 4096) return 0;
    pak_read(p, *off, head, 4);
    return memcmp(head, "!SMN", 4) ? 0 : (size + 2047) / 2048;
}

/* w x h x 3 from the words of a frame. 0 = done. */
static int frame_picture(const uint16_t *in, size_t count, const Frame *f, uint8_t *rgb) {
    static int16_t blk[6][64];
    size_t pos = 0;
    for (int x = 0; x < f->cw; x += 16)
        for (int y = 0; y < f->ch; y += 16) {
            for (int i = 0; i < 6; i++)
                if (!read_block(in, count, &pos, blk[i])) return 1;
            if (x < f->w && y < f->h) colour(rgb + (y * f->w + x) * 3, f->w * 3, blk[0], blk[1], blk + 2, f->w - x, f->h - y);
        }
    return 0;
}

static void list_animations(Pak *p) {
    static uint8_t rgb[VW * 336 * 3];
    for (size_t i = 0; i < p->count; i++) {
        uint32_t off, sectors = stream_at(p, i, &off), frames = 0;
        uint8_t magic[4];
        for (uint32_t s = 1; s < sectors; s++) {
            pak_read(p, off + s * 2048, magic, 4);
            frames += !memcmp(magic, "!RMN", 4);
        }
        if (!frames || frames > ANIM_FRAMES) continue;
        for (uint32_t s = 1; s < sectors; s++) {
            Frame f;
            if (!frame_at(p, off, sectors, s, &f)) continue;
            size_t count = unpack(p, f.off, f.size);
            if (count && !frame_picture(words, count, &f, rgb))
                printf("%zu %u %08x %zu %d %d %d\n", i, (unsigned)s, (unsigned)crc32_of(words, count), count, f.w, f.h, f.ch);
        }
    }
}

/* ---- pass 1: Scale2x with a colour tolerance (dualpass.scale2x and nearness, to the dot) ------------------------------------------- */
static int near(uint32_t a, uint32_t b) {
    if (a == b) return 1;
    int r = a >> 19 & 31, g = a >> 11 & 31, bl = a >> 3 & 31, r2 = b >> 19 & 31, g2 = b >> 11 & 31, bl2 = b >> 3 & 31;
    double l = 0.299 * r + 0.587 * g + 0.114 * bl, l2 = 0.299 * r2 + 0.587 * g2 + 0.114 * bl2;
    return fabs(l - l2) * 2 + (abs((r - g) - (r2 - g2)) + abs((bl - g) - (bl2 - g2))) / 2.0 <= 3.0;
}

static void scale2x(const uint32_t *in, int w, int h, uint32_t *out) {
    int W = w * 2;
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++) {
            uint32_t p = in[y * w + x], up = in[(y ? y - 1 : y) * w + x], dn = in[(y < h - 1 ? y + 1 : y) * w + x];
            uint32_t lf = in[y * w + (x ? x - 1 : 0)], rt = in[y * w + (x < w - 1 ? x + 1 : x)];
            uint32_t *o = out + y * 2 * W + x * 2;
            o[0] = o[1] = o[W] = o[W + 1] = p;
            if (up != dn && lf != rt && !near(up, dn) && !near(lf, rt)) {
                if (near(lf, up)) o[0] = lf;
                if (near(up, rt)) o[1] = rt;
                if (near(lf, dn)) o[W] = lf;
                if (near(dn, rt)) o[W + 1] = rt;
            }
        }
}

/* One picture of the disc, w x h x 3: written as it is, and after Scale2x for the model. */
static void write_pass1(const uint8_t *rgb, int w, int h, const char *work, size_t image) {
    char path[1200];
    snprintf(path, sizeof path, "%s/orig/%05zu.rgb", work, image);
    FILE *f = fopen(path, "wb");
    if (!f || fwrite(rgb, 1, (size_t)w * h * 3, f) != (size_t)w * h * 3 || fclose(f)) die("cannot write", path);
    int w2 = w + 2 * PAD, h2 = h + 2 * PAD;
    uint32_t *pad = room((size_t)w2 * h2 * 4), *big = room((size_t)w2 * h2 * 16);
    for (int y = 0; y < h2; y++)
        for (int x = 0; x < w2; x++) {
            const uint8_t *s = rgb + (clamp(y - PAD, 0, h - 1) * w + clamp(x - PAD, 0, w - 1)) * 3;
            pad[y * w2 + x] = (uint32_t)s[0] << 16 | (uint32_t)s[1] << 8 | s[2];
        }
    scale2x(pad, w2, h2, big);
    uint8_t *out = room((size_t)w2 * h2 * 16);
    for (size_t i = 0; i < (size_t)w2 * h2 * 4; i++) {
        out[i * 4] = (uint8_t)(big[i] >> 16); out[i * 4 + 1] = (uint8_t)(big[i] >> 8); out[i * 4 + 2] = (uint8_t)big[i]; out[i * 4 + 3] = 255;
    }
    snprintf(path, sizeof path, "%s/src/%05zu.png", work, image);
    if (!stbi_write_png(path, w2 * 2, h2 * 2, 4, out, w2 * 8)) die("cannot write", path);
    free(out); free(big); free(pad);
}

/* A view (N) or a frame of an animation (N:entry:sector). */
static void pass1(Pak *p, const char *work, const char *what) {
    static uint8_t rgb[VW * 336 * 3];
    size_t image = 0, entry = 0;
    unsigned sector = 0;
    if (sscanf(what, "%zu:%zu:%u", &image, &entry, &sector) == 3) {
        Frame f;
        uint32_t off, sectors = entry < p->count ? stream_at(p, entry, &off) : 0;
        size_t count = sectors && frame_at(p, off, sectors, sector, &f) ? unpack(p, f.off, f.size) : 0;
        if (!count || frame_picture(words, count, &f, rgb)) die("cannot decode an animation of this disc", "");
        write_pass1(rgb, f.w, f.h, work, image);
    } else {
        uint32_t off, size;
        image = (size_t)atol(what);
        int h = image < p->count ? view_height(p, image, &off, &size) : 0;
        size_t count = h ? unpack(p, off, size) : 0;
        if (!count || picture(words, count, h, rgb)) die("cannot decode a view of this disc", "");
        write_pass1(rgb, VW, h, work, image);
    }
}

/* ---- after pass 2 (dualpass.damaged and keep_colour, to the dot) ---------------------------------------------------------------- */
/* Some graphics cards return noise for a part of a picture and report no error: every dot is compared with the one it was made from. */
static int damaged(const uint8_t *b, int W, const uint8_t *src, int sw, int sh) {
    const int pad = 2 * PAD;
    int gw = (sw - 2 * pad + 15) / 16, gh = (sh - 2 * pad + 15) / 16;
    long *large = room((size_t)gw * gh * 2 * sizeof *large);
    memset(large, 0, (size_t)gw * gh * 2 * sizeof *large);
    int bad = 0;
    for (int y0 = pad; y0 < sh - pad; y0 += 8)
        for (int x0 = pad; x0 < sw - pad; x0 += 8) {
            long err = 0, n = 0;
            for (int y = y0; y < y0 + 8 && y < sh - pad; y++) {
                for (int k = 0; k < 3; k++)
                    for (int x = x0; x < x0 + 8 && x < sw - pad; x++) {
                        int v = src[(y * sw + x) * 4 + k];
                        const uint8_t *o = b + ((size_t)y * 2 * W + x * 2) * 3 + k;
                        err += abs(o[0] - v) + abs(o[3] - v) + abs(o[(size_t)W * 3] - v) + abs(o[(size_t)W * 3 + 3] - v);
                    }
                n += (x0 + 8 < sw - pad ? 8 : sw - pad - x0);
            }
            if (n >= 16 && err > 70 * 12 * n) bad = 1;
            long *g = large + ((y0 - pad) / 16 * gw + (x0 - pad) / 16) * 2;
            g[0] += err; g[1] += n;
        }
    for (int i = 0; i < gw * gh; i++)
        if (large[i * 2 + 1] >= 16 && large[i * 2] > 55 * 12 * large[i * 2 + 1]) bad = 1;
    free(large);
    return bad;
}

/* The model moves flat colours by a few levels: give every 16 x 16 dot square of the view its average colour back, the correction
 * changing smoothly from one square to the next. big: W4 x H4 x 3, orig: w x h x 3. */
static void keep_colour(uint8_t *big, const uint8_t *orig, int w, int h) {
    int W = w * 4, H = h * 4, cx_n = (w + 15) / 16, cy_n = (h + 15) / 16;
    double *off = room((size_t)cx_n * cy_n * 3 * sizeof *off);
    for (int cy = 0; cy < cy_n; cy++)
        for (int cx = 0; cx < cx_n; cx++)
            for (int k = 0; k < 3; k++) {
                int cw = w - cx * 16 < 16 ? w - cx * 16 : 16, ch = h - cy * 16 < 16 ? h - cy * 16 : 16;
                long want = 0, got = 0;
                for (int y = cy * 16; y < cy * 16 + ch; y++)
                    for (int x = cx * 16; x < cx * 16 + cw; x++) want += orig[(y * w + x) * 3 + k];
                for (int y = cy * 64; y < cy * 64 + ch * 4; y++)
                    for (int x = cx * 64; x < cx * 64 + cw * 4; x++) got += big[((size_t)y * W + x) * 3 + k];
                off[(cy * cx_n + cx) * 3 + k] = (double)want / (cw * ch) - (double)got / (cw * ch * 16);
            }
    for (int cy = 0; cy < cy_n; cy++)
        for (int cx = 0; cx < cx_n; cx++)
            for (int sy = 0; sy < 4; sy++)
                for (int sx = 0; sx < 4; sx++) {
                    int x0 = cx * 64 + sx * 16, y0 = cy * 64 + sy * 16, cw = W - x0 < 16 ? W - x0 : 16, ch = H - y0 < 16 ? H - y0 : 16;
                    if (cw <= 0 || ch <= 0) continue;
                    double fx = (sx - 1.5) / 4, fy = (sy - 1.5) / 4;
                    int dx = fx > 0 ? 1 : -1, dy = fy > 0 ? 1 : -1;
                    fx = fabs(fx); fy = fabs(fy);
                    const double *o = off + (cy * cx_n + cx) * 3;
                    const double *p = cx + dx >= 0 && cx + dx < cx_n ? off + (cy * cx_n + cx + dx) * 3 : o;
                    const double *q = cy + dy >= 0 && cy + dy < cy_n ? off + ((cy + dy) * cx_n + cx) * 3 : o;
                    const double *r = cx + dx >= 0 && cx + dx < cx_n && cy + dy >= 0 && cy + dy < cy_n ? off + ((cy + dy) * cx_n + cx + dx) * 3 : o;
                    for (int k = 0; k < 3; k++) {
                        int d = (int)nearbyint((o[k] * (1 - fx) + p[k] * fx) * (1 - fy) + (q[k] * (1 - fx) + r[k] * fx) * fy);
                        if (!d) continue;
                        d = clamp(d, -64, 64);
                        for (int y = y0; y < y0 + ch; y++)
                            for (int x = x0; x < x0 + cw; x++) {
                                uint8_t *v = big + ((size_t)y * W + x) * 3 + k;
                                *v = (uint8_t)clamp(*v + d, 0, 255);
                            }
                    }
                }
    free(off);
}

/* 4x -> scale x (2 or 3), each dot the average of the area it covers. */
static void shrink(const uint8_t *in, int W, int H, int scale, uint8_t *out) {
    int ow = W / 4 * scale, oh = H / 4 * scale;
    for (int y = 0; y < oh; y++)
        for (int x = 0; x < ow; x++)
            for (int k = 0; k < 3; k++) {
                /* in units of 1/scale of an input dot, an output dot is 4 wide */
                long sum = 0;
                for (int v = y * 4; v < y * 4 + 4;) {
                    int row = v / scale, nv = (row + 1) * scale < y * 4 + 4 ? (row + 1) * scale : y * 4 + 4;
                    for (int u = x * 4; u < x * 4 + 4;) {
                        int col = u / scale, nu = (col + 1) * scale < x * 4 + 4 ? (col + 1) * scale : x * 4 + 4;
                        sum += (long)in[((size_t)row * W + col) * 3 + k] * (nu - u) * (nv - v);
                        u = nu;
                    }
                    v = nv;
                }
                out[((size_t)y * ow + x) * 3 + k] = (uint8_t)((sum + 8) / 16);
            }
}

/* 0: written. 1: the graphics card damaged the picture. */
static int finish(const char *work, const char *dest, int scale, int quality, const char *what) {
    size_t entry = (size_t)atol(what);
    const char *colon = strchr(what, ':');
    const int width = colon ? atoi(colon + 1) : VW;
    if (width < 16 || width > VW) die("not a picture:", what);
    char path[1200], done[1200];
    snprintf(path, sizeof path, "%s/orig/%05zu.rgb", work, entry);
    size_t n;
    uint8_t *orig = whole_file(path, &n);
    int h = (int)(n / ((size_t)width * 3)), sw = (width + 2 * PAD) * 2, sh = (h + 2 * PAD) * 2;
    int w1 = 0, h1 = 0, w2 = 0, h2 = 0, c = 0;
    snprintf(path, sizeof path, "%s/src/%05zu.png", work, entry);
    uint8_t *src = stbi_load(path, &w1, &h1, &c, 4);
    snprintf(path, sizeof path, "%s/big/%05zu.png", work, entry);
    uint8_t *big = stbi_load(path, &w2, &h2, &c, 3);
    if (!src || w1 != sw || h1 != sh) die("cannot read the picture of pass 1 for", path);
    int bad = !big || w2 != sw * 2 || h2 != sh * 2 || damaged(big, w2, src, sw, sh);
    if (!bad) {
        uint8_t *cut = room((size_t)width * h * 48);
        for (int y = 0; y < h * 4; y++) memcpy(cut + (size_t)y * width * 12, big + (((size_t)y + PAD * 4) * w2 + PAD * 4) * 3, (size_t)width * 12);
        keep_colour(cut, orig, width, h);
        uint8_t *out = cut;
        if (scale != 4) {
            out = room((size_t)width * scale * h * scale * 3);
            shrink(cut, width * 4, h * 4, scale, out);
        }
        snprintf(path, sizeof path, "%s/%05zu.tmp", dest, entry);
        snprintf(done, sizeof done, "%s/%05zu.jpg", dest, entry);
        if (!stbi_write_jpg(path, width * scale, h * scale, 3, out, quality)) die("cannot write", path);
        remove(done);
        if (rename(path, done)) die("cannot write", done);
        if (out != cut) free(out);
        free(cut);
    }
    stbi_image_free(big); stbi_image_free(src); free(orig);
    return bad;
}

int main(int argc, char **argv) {
    stbi_write_png_compression_level = 3;           /* these files live for a few seconds */
    if (argc >= 6 && !strcmp(argv[1], "list")) {
        Pak p;
        pak_open(&p, argv + 2);
        for (size_t i = 0; i < p.count; i++) {
            uint32_t off, size;
            int h = view_height(&p, i, &off, &size);
            size_t count = h ? unpack(&p, off, size) : 0;
            if (count) printf("%zu %08x %zu %d\n", i, (unsigned)crc32_of(words, count), count, h);
        }
        return 0;
    }
    if (argc >= 6 && !strcmp(argv[1], "anim")) {
        Pak p;
        pak_open(&p, argv + 2);
        list_animations(&p);
        return 0;
    }
    if (argc >= 8 && !strcmp(argv[1], "pass1")) {
        Pak p;
        pak_open(&p, argv + 2);
        for (int a = 7; a < argc; a++) pass1(&p, argv[6], argv[a]);
        return 0;
    }
    if (argc >= 7 && !strcmp(argv[1], "finish")) {
        int scale = atoi(argv[4]), quality = atoi(argv[5]);
        if (scale < 2 || scale > 4) die("scale is 2, 3 or 4, not", argv[4]);
        for (int a = 6; a < argc; a++)
            if (finish(argv[2], argv[3], scale, quality, argv[a])) printf("damaged %ld\n", atol(argv[a]));
        return 0;
    }
    fprintf(stderr, "still_tool list|anim|pass1|finish ... (see the top of still_tool.c)\n");
    return 2;
}

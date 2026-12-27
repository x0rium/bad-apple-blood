// High-precision Complex Fourier Series extractor for BAD APPLE!!
// Upgrades over v1:
//   - Native 512x384 resolution (vs 320x240)
//   - Exact sub-pixel grayscale-interpolated Marching Squares (eliminates pixel staircases!)
//   - DFT_N = 1024 arclength samples (zero aliasing up to k = +/-127)
//   - Up to 160 harmonics on hero contour, 96/52/28 on secondary contours, 28 contours/frame
//   - quant14 (v * 8192.0) = 4x finer coefficient resolution in i16!
//   - Kept harmonics sorted by |k| ascending -> better gzip compression + smooth progressive low-pass scroll!
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#define W 512
#define H 384
#define PW (W + 2)
#define PH (H + 2)
#define MAX_SEGS 262144
#define MAX_LOOPS 1024
#define MAX_KEEP_LOOPS 28
#define DFT_N 1024
#define MAX_FREQ 127
#define MAX_HARM_CAP 160
#define PI 3.14159265358979323846

typedef struct {
    int a_key, b_key;
    float ax, ay, bx, by;
    int used;
} Seg;

typedef struct {
    float x[16384];
    float y[16384];
    int n;
    float perim;
} Loop;

typedef struct {
    int8_t k;
    float re, im;
    float amp;
} Harm;

typedef struct {
    int16_t dc_re, dc_im;
    uint8_t n_harm;
    int8_t k[MAX_HARM_CAP];
    int16_t re[MAX_HARM_CAP];
    int16_t im[MAX_HARM_CAP];
} EncContour;

// Edge key identifies the exact grid edge midpoint (top/bottom/left/right) so segments chain cleanly
// even with continuous sub-pixel coordinates!
static inline int vkey(int gx, int gy) {
    return (gy << 12) | gx;
}

static Seg segs[MAX_SEGS];
static int n_segs = 0;

#define HT_SIZE (1 << 19)
static int ht_head[HT_SIZE];
static int seg_next[MAX_SEGS];

static inline int ht_slot(int key) {
    return ((uint32_t)key * 2654435761u) & (HT_SIZE - 1);
}

static void add_seg(int ka, float ax, float ay, int kb, float bx, float by) {
    if (n_segs >= MAX_SEGS) return;
    segs[n_segs].a_key = ka;
    segs[n_segs].b_key = kb;
    segs[n_segs].ax = ax;
    segs[n_segs].ay = ay;
    segs[n_segs].bx = bx;
    segs[n_segs].by = by;
    segs[n_segs].used = 0;
    int sl = ht_slot(ka);
    seg_next[n_segs] = ht_head[sl];
    ht_head[sl] = n_segs;
    n_segs++;
}

static int find_next_seg(int key) {
    int sl = ht_slot(key);
    for (int idx = ht_head[sl]; idx != -1; idx = seg_next[idx]) {
        if (!segs[idx].used && segs[idx].a_key == key) return idx;
    }
    return -1;
}

static Loop loops[MAX_LOOPS];

static int cmp_loop_desc(const void *a, const void *b) {
    const Loop *la = (const Loop *)a;
    const Loop *lb = (const Loop *)b;
    if (lb->perim > la->perim) return 1;
    if (lb->perim < la->perim) return -1;
    return 0;
}

static int cmp_harm_desc(const void *a, const void *b) {
    const Harm *ha = (const Harm *)a;
    const Harm *hb = (const Harm *)b;
    if (hb->amp > ha->amp) return 1;
    if (hb->amp < ha->amp) return -1;
    return 0;
}

static int cmp_harm_freq(const void *a, const void *b) {
    int ka = ((const Harm *)a)->k;
    int kb = ((const Harm *)b)->k;
    int aa = ka < 0 ? -ka : ka;
    int ab = kb < 0 ? -kb : kb;
    if (aa != ab) return aa - ab;
    return ka - kb;
}

static int16_t quant14(float v) {
    float q = roundf(v * 8192.0f);
    if (q > 32767.0f) q = 32767.0f;
    if (q < -32768.0f) q = -32768.0f;
    return (int16_t)q;
}

static float cos_tbl[DFT_N];
static float sin_tbl[DFT_N];

static void init_trig(void) {
    for (int i = 0; i < DFT_N; i++) {
        double a = 2.0 * PI * (double)i / (double)DFT_N;
        cos_tbl[i] = (float)cos(a);
        sin_tbl[i] = (float)sin(a);
    }
}

static void encode_loop_fourier(const Loop *lp, int max_h, EncContour *out) {
    static float cum[16385];
    cum[0] = 0.0f;
    for (int i = 0; i < lp->n; i++) {
        int j = (i + 1) % lp->n;
        float dx = lp->x[j] - lp->x[i];
        float dy = lp->y[j] - lp->y[i];
        cum[i + 1] = cum[i] + sqrtf(dx * dx + dy * dy);
    }
    float total = cum[lp->n];
    float zr[DFT_N], zi[DFT_N];
    int cur = 0;
    const float inv_half_w = 1.0f / (W * 0.5f); // 1/256
    for (int s = 0; s < DFT_N; s++) {
        float target = (total * s) / (float)DFT_N;
        while (cur + 1 < lp->n && cum[cur + 1] < target) cur++;
        float seg_len = cum[cur + 1] - cum[cur];
        float t = (seg_len > 1e-6f) ? ((target - cum[cur]) / seg_len) : 0.0f;
        int nxt = (cur + 1) % lp->n;
        float px = lp->x[cur] + (lp->x[nxt] - lp->x[cur]) * t;
        float py = lp->y[cur] + (lp->y[nxt] - lp->y[cur]) * t;
        // Shift back by 1px padding, normalize into [-1..1] x [-0.75..0.75]
        zr[s] = ((px - 1.0f) * inv_half_w) - 1.0f;
        zi[s] = ((py - 1.0f) * inv_half_w) - 0.75f;
    }

    float dc_r = 0.0f, dc_i = 0.0f;
    for (int j = 0; j < DFT_N; j++) { dc_r += zr[j]; dc_i += zi[j]; }
    dc_r /= DFT_N; dc_i /= DFT_N;
    out->dc_re = quant14(dc_r);
    out->dc_im = quant14(dc_i);

    Harm harms[MAX_FREQ * 2];
    int nh = 0;
    float total_energy = 0.0f;
    for (int k = -MAX_FREQ; k <= MAX_FREQ; k++) {
        if (k == 0) continue;
        float sr = 0.0f, si = 0.0f;
        for (int j = 0; j < DFT_N; j++) {
            unsigned int idx = ((unsigned int)(k * j)) & (DFT_N - 1u);
            float ca = cos_tbl[idx];
            float sa = -sin_tbl[idx];
            sr += zr[j] * ca - zi[j] * sa;
            si += zr[j] * sa + zi[j] * ca;
        }
        sr /= DFT_N; si /= DFT_N;
        float e = sr * sr + si * si;
        total_energy += e;
        harms[nh].k = (int8_t)k;
        harms[nh].re = sr;
        harms[nh].im = si;
        harms[nh].amp = sqrtf(e);
        nh++;
    }
    qsort(harms, nh, sizeof(Harm), cmp_harm_desc);

    float acc = 0.0f;
    int keep = 0;
    for (int i = 0; i < nh && keep < max_h; i++) {
        acc += harms[i].amp * harms[i].amp;
        keep++;
        // Keep ultra-high precision (99.999% energy) so fine fingers/hair tips stay razor sharp!
        if (keep >= 56 && total_energy > 1e-9f && (acc / total_energy) >= 0.99999f) break;
    }
    // Sort kept harmonics by |k| ascending -> smaller gzip + clean progressive low-pass on scroll wheel!
    qsort(harms, keep, sizeof(Harm), cmp_harm_freq);
    for (int i = 0; i < keep; i++) {
        out->k[i] = harms[i].k;
        out->re[i] = quant14(harms[i].re);
        out->im[i] = quant14(harms[i].im);
    }
    out->n_harm = (uint8_t)keep;
}

static inline float edge_t(float v0, float v1) {
    float d = v1 - v0;
    if (fabsf(d) < 1e-4f) return 0.5f;
    float t = (0.5f - v0) / d;
    if (t < 0.04f) t = 0.04f;
    if (t > 0.96f) t = 0.96f;
    return t;
}

static void extract_frame(const uint8_t *gray, uint8_t *bg_white_out, EncContour *out_contours, int *n_out) {
    int border_white = 0, border_tot = 0;
    for (int x = 0; x < W; x++) {
        border_white += (gray[x] >= 128) + (gray[(H - 1) * W + x] >= 128);
        border_tot += 2;
    }
    for (int y = 0; y < H; y++) {
        border_white += (gray[y * W] >= 128) + (gray[y * W + (W - 1)] >= 128);
        border_tot += 2;
    }
    uint8_t bg_white = (border_white * 2 > border_tot) ? 1 : 0;
    *bg_white_out = bg_white;

    static float fgrid[PH][PW];
    memset(fgrid, 0, sizeof(fgrid));
    for (int y = 0; y < H; y++) {
        for (int x = 0; x < W; x++) {
            float v = (float)gray[y * W + x] / 255.0f;
            fgrid[y + 1][x + 1] = bg_white ? (1.0f - v) : v;
        }
    }

    n_segs = 0;
    memset(ht_head, -1, sizeof(ht_head));
    for (int y = 0; y < PH - 1; y++) {
        for (int x = 0; x < PW - 1; x++) {
            float ftl = fgrid[y][x];
            float ftr = fgrid[y][x + 1];
            float fbr = fgrid[y + 1][x + 1];
            float fbl = fgrid[y + 1][x];
            int tl = (ftl >= 0.5f);
            int tr = (ftr >= 0.5f);
            int br = (fbr >= 0.5f);
            int bl = (fbl >= 0.5f);
            int mask = (tl << 3) | (tr << 2) | (br << 1) | bl;
            if (mask == 0 || mask == 15) continue;

            // Exact sub-pixel interpolated edge crossings!
            int tk = vkey(2 * x + 1, 2 * y);
            float tx = (float)x + edge_t(ftl, ftr), ty = (float)y;

            int rk = vkey(2 * x + 2, 2 * y + 1);
            float rx = (float)(x + 1), ry = (float)y + edge_t(ftr, fbr);

            int bk = vkey(2 * x + 1, 2 * y + 2);
            float bx = (float)x + edge_t(fbl, fbr), by = (float)(y + 1);

            int lk = vkey(2 * x, 2 * y + 1);
            float lx = (float)x, ly = (float)y + edge_t(ftl, fbl);

            switch (mask) {
                case 1:  add_seg(lk, lx, ly, bk, bx, by); break;
                case 2:  add_seg(bk, bx, by, rk, rx, ry); break;
                case 3:  add_seg(lk, lx, ly, rk, rx, ry); break;
                case 4:  add_seg(rk, rx, ry, tk, tx, ty); break;
                case 5:  add_seg(lk, lx, ly, tk, tx, ty); add_seg(rk, rx, ry, bk, bx, by); break;
                case 6:  add_seg(bk, bx, by, tk, tx, ty); break;
                case 7:  add_seg(lk, lx, ly, tk, tx, ty); break;
                case 8:  add_seg(tk, tx, ty, lk, lx, ly); break;
                case 9:  add_seg(tk, tx, ty, bk, bx, by); break;
                case 10: add_seg(tk, tx, ty, rk, rx, ry); add_seg(bk, bx, by, lk, lx, ly); break;
                case 11: add_seg(tk, tx, ty, rk, rx, ry); break;
                case 12: add_seg(rk, rx, ry, lk, lx, ly); break;
                case 13: add_seg(rk, rx, ry, bk, bx, by); break;
                case 14: add_seg(bk, bx, by, lk, lx, ly); break;
            }
        }
    }

    int n_loops = 0;
    for (int i = 0; i < n_segs && n_loops < MAX_LOOPS; i++) {
        if (segs[i].used) continue;
        Loop *lp = &loops[n_loops];
        lp->n = 0;
        lp->perim = 0.0f;
        int cur = i;
        int start_key = segs[i].a_key;
        int closed = 0;
        while (cur != -1 && lp->n < 16384) {
            segs[cur].used = 1;
            lp->x[lp->n] = segs[cur].ax;
            lp->y[lp->n] = segs[cur].ay;
            float dx = segs[cur].bx - segs[cur].ax;
            float dy = segs[cur].by - segs[cur].ay;
            lp->perim += sqrtf(dx * dx + dy * dy);
            lp->n++;
            if (segs[cur].b_key == start_key) { closed = 1; break; }
            cur = find_next_seg(segs[cur].b_key);
        }
        if (closed && lp->n >= 12 && lp->perim >= 18.0f) {
            n_loops++;
        }
    }

    qsort(loops, n_loops, sizeof(Loop), cmp_loop_desc);
    int keep = (n_loops < MAX_KEEP_LOOPS) ? n_loops : MAX_KEEP_LOOPS;
    for (int i = 0; i < keep; i++) {
        int max_h = (i == 0) ? 160 : ((i < 4) ? 96 : ((i < 12) ? 52 : 28));
        encode_loop_fourier(&loops[i], max_h, &out_contours[i]);
    }
    *n_out = keep;
}

static void wr_u32(FILE *f, uint32_t v) {
    uint8_t b[4] = { v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF, (v >> 24) & 0xFF };
    fwrite(b, 1, 4, f);
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "Usage: %s <raw_512x384_gray> <out.bf01>\n", argv[0]);
        return 1;
    }
    const char *in_path = argv[1];
    const char *out_path = argv[2];
    const int fps = 20;
    init_trig();

    FILE *fin = fopen(in_path, "rb");
    if (!fin) { perror("fopen in"); return 1; }

    typedef struct { uint8_t *data; size_t len; } FBuf;
    size_t fcap = 4096;
    FBuf *fbufs = (FBuf *)calloc(fcap, sizeof(FBuf));
    if (!fbufs) { fprintf(stderr, "Error: out of memory\n"); fclose(fin); return 1; }
    uint8_t frame[W * H];
    int n_frames = 0;
    long long total_contours = 0, total_harmonics = 0;

    while (fread(frame, 1, W * H, fin) == W * H) {
        if ((size_t)n_frames >= fcap) {
            size_t new_cap = fcap * 2u;
            FBuf *nb = (FBuf *)realloc(fbufs, new_cap * sizeof(FBuf));
            if (!nb) {
                fprintf(stderr, "Error: out of memory growing frame table\n");
                for (int i = 0; i < n_frames; i++) free(fbufs[i].data);
                free(fbufs);
                fclose(fin);
                return 1;
            }
            fbufs = nb;
            fcap = new_cap;
        }
        uint8_t bg_white = 0;
        EncContour cs[MAX_KEEP_LOOPS];
        int nc = 0;
        extract_frame(frame, &bg_white, cs, &nc);
        total_contours += nc;

        size_t sz = 1;
        for (int i = 0; i < nc; i++) {
            sz += 1 + 4 + cs[i].n_harm * 5;
            total_harmonics += cs[i].n_harm;
        }
        uint8_t *buf = (uint8_t *)malloc(sz);
        if (!buf) {
            fprintf(stderr, "Error: out of memory allocating frame %d\n", n_frames);
            for (int i = 0; i < n_frames; i++) free(fbufs[i].data);
            free(fbufs);
            fclose(fin);
            return 1;
        }
        size_t p = 0;
        buf[p++] = (uint8_t)((bg_white << 7) | (nc & 0x7F));
        for (int i = 0; i < nc; i++) {
            int nh = cs[i].n_harm;
            buf[p++] = (uint8_t)nh;
            buf[p++] = cs[i].dc_re & 0xFF; buf[p++] = (cs[i].dc_re >> 8) & 0xFF;
            buf[p++] = cs[i].dc_im & 0xFF; buf[p++] = (cs[i].dc_im >> 8) & 0xFF;
            for (int h = 0; h < nh; h++) buf[p++] = (uint8_t)cs[i].k[h];
            for (int h = 0; h < nh; h++) { buf[p++] = cs[i].re[h] & 0xFF; buf[p++] = (cs[i].re[h] >> 8) & 0xFF; }
            for (int h = 0; h < nh; h++) { buf[p++] = cs[i].im[h] & 0xFF; buf[p++] = (cs[i].im[h] >> 8) & 0xFF; }
        }
        fbufs[n_frames].data = buf;
        fbufs[n_frames].len = p;
        n_frames++;
        if (n_frames % 500 == 0) fprintf(stderr, "  encoded %d frames...\n", n_frames);
    }
    fclose(fin);

    if (n_frames == 0) {
        fprintf(stderr, "Error: no complete frames read from %s\n", in_path);
        free(fbufs);
        return 1;
    }

    FILE *fout = fopen(out_path, "wb");
    if (!fout) {
        perror("fopen out");
        for (int i = 0; i < n_frames; i++) free(fbufs[i].data);
        free(fbufs);
        return 1;
    }
    fwrite("BF01", 1, 4, fout);
    wr_u32(fout, fps);
    wr_u32(fout, n_frames);
    uint32_t off = 12 + (n_frames + 1) * 4;
    for (int i = 0; i < n_frames; i++) {
        wr_u32(fout, off);
        off += (uint32_t)fbufs[i].len;
    }
    wr_u32(fout, off);
    for (int i = 0; i < n_frames; i++) {
        fwrite(fbufs[i].data, 1, fbufs[i].len, fout);
        free(fbufs[i].data);
    }
    fclose(fout);
    free(fbufs);

    fprintf(stderr, "Done! %d frames -> %s (%u bytes raw, avg %.2f contours, avg %.1f harmonics/contour)\n",
            n_frames, out_path, off,
            (double)total_contours / (double)n_frames,
            total_contours ? (double)total_harmonics / (double)total_contours : 0.0);
    return 0;
}

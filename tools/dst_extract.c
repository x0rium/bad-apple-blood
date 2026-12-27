// Extracts a completely independent 2D Discrete Sine Transform (2D DST-I) representation
// directly from raw Bad Apple!! video frames (ZERO dependence on BF01 Fourier contours!).
//
// Each frame I(x, y) on W x H (80 x 60) is decomposed into orthogonal 2D standing sine waves:
//   I(x, y) ~= sum_{m=1}^{M} a_m * sin(pi * u_m * (x+1)/(W+1)) * sin(pi * v_m * (y+1)/(H+1))
//
// Binary format `BS01`:
//   Header (16 bytes): "BS01", fps (u32), nframes (u32), max_u (u8), max_v (u8), max_m (u8), flags (u8)
//   Offset table: (nframes + 1) * u32
//   Per frame:
//     flags_count (u8): bit 7 = bg_white (1 = inverted frame encoded), bits 0..6 = M (0..127)
//     scale_u16 (u16): max_abs * 4096.0 (so amp_i8 in [-127..127] scales accurately!)
//     u[M] (u8 each, 1..MAX_U)
//     v[M] (u8 each, 1..MAX_V)
//     a[M] (i8 each, -127..127)
//
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

#define W 80
#define H 60
#define MAX_U 40
#define MAX_V 32
#define MAX_M 48

static void wr_u32(FILE *f, uint32_t v) {
    uint8_t b[4] = {
        (uint8_t)(v & 0xFFu),
        (uint8_t)((v >> 8) & 0xFFu),
        (uint8_t)((v >> 16) & 0xFFu),
        (uint8_t)((v >> 24) & 0xFFu)
    };
    fwrite(b, 1, 4, f);
}

typedef struct {
    uint8_t u;
    uint8_t v;
    float coeff;
    float abs_c;
} Mode;

static int cmp_mode(const void *a, const void *b) {
    float da = ((const Mode *)a)->abs_c;
    float db = ((const Mode *)b)->abs_c;
    if (db > da) return 1;
    if (db < da) return -1;
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <raw_80x60_gray> <fps> <out.bs01> [max_m]\n", argv[0]);
        return 1;
    }
    const char *in_path = argv[1];
    int fps_i = atoi(argv[2]);
    if (fps_i <= 0) {
        fprintf(stderr, "Error: fps must be > 0\n");
        return 1;
    }
    uint32_t fps = (uint32_t)fps_i;
    const char *out_path = argv[3];
    int max_m = (argc >= 5) ? atoi(argv[4]) : MAX_M;
    if (max_m < 1) max_m = 1;
    if (max_m > 127) max_m = 127;

    FILE *fin = fopen(in_path, "rb");
    if (!fin) { perror("fopen in"); return 1; }
    if (fseek(fin, 0, SEEK_END) != 0) { perror("fseek"); fclose(fin); return 1; }
    long fsize = ftell(fin);
    if (fsize < (long)(W * H)) {
        fprintf(stderr, "Error: input file too small or non-seekable (%ld bytes)\n", fsize);
        fclose(fin);
        return 1;
    }
    fseek(fin, 0, SEEK_SET);
    uint32_t nframes = (uint32_t)(fsize / (W * H));
    fprintf(stderr, "BS01 extractor: %u frames (%dx%d), basis %dx%d, top %d 2D sine modes\n",
            nframes, W, H, MAX_U, MAX_V, max_m);

    // Precompute exact orthonormal 1D DST-I basis matrices:
    //   phi_x[u][x] = sqrt(2/(W+1)) * sin(pi * (u+1) * (x+1) / (W+1))
    //   phi_y[v][y] = sqrt(2/(H+1)) * sin(pi * (v+1) * (y+1) / (H+1))
    // Note: For clean reconstruction without huge constants, store raw unnormalized sine coefficients
    // multiplied by 2/(W+1) * 2/(H+1) so:
    //   I(x, y) = sum a_m * sin(pi * u_m * (x+1)/(W+1)) * sin(pi * v_m * (y+1)/(H+1))
    // That makes the Blood WASM evaluator super clean (just sin*sin with no scale factor!).
    static float sx[MAX_U][W];
    static float sy[MAX_V][H];
    const float norm_x = 2.0f / (float)(W + 1);
    const float norm_y = 2.0f / (float)(H + 1);
    for (int u = 0; u < MAX_U; u++) {
        for (int x = 0; x < W; x++) {
            sx[u][x] = sinf((float)M_PI * (float)(u + 1) * (float)(x + 1) / (float)(W + 1));
        }
    }
    for (int v = 0; v < MAX_V; v++) {
        for (int y = 0; y < H; y++) {
            sy[v][y] = sinf((float)M_PI * (float)(v + 1) * (float)(y + 1) / (float)(H + 1));
        }
    }

    uint32_t *offsets = (uint32_t *)calloc((size_t)nframes + 1u, sizeof(uint32_t));
    size_t cap = (size_t)nframes * (3u + (size_t)max_m * 3u) + 1024u;
    uint8_t *payload = (uint8_t *)malloc(cap);
    if (!offsets || !payload) {
        fprintf(stderr, "Error: out of memory allocating buffers\n");
        free(offsets);
        free(payload);
        fclose(fin);
        return 1;
    }
    size_t plen = 0;

    uint8_t frame[W * H];
    float img[H][W];
    float tmp[H][MAX_U];
    Mode modes[MAX_U * MAX_V];

    double sum_iou = 0.0;
    int valid_frames = 0;
    size_t total_modes = 0;
    uint32_t actual_frames = 0;

    for (uint32_t fi = 0; fi < nframes; fi++) {
        if (fread(frame, 1, W * H, fin) != W * H) break;
        offsets[actual_frames] = (uint32_t)plen;
        actual_frames++;

        // Detect border polarity (matches fourier_extract.c >= 128 threshold)
        int border_white = 0, border_cnt = 0;
        for (int x = 0; x < W; x++) {
            if (frame[x] >= 128) border_white++;
            if (frame[(H - 1) * W + x] >= 128) border_white++;
            border_cnt += 2;
        }
        for (int y = 0; y < H; y++) {
            if (frame[y * W] >= 128) border_white++;
            if (frame[y * W + (W - 1)] >= 128) border_white++;
            border_cnt += 2;
        }
        int bg_white = (border_white * 2 > border_cnt) ? 1 : 0;

        int fg_count = 0;
        for (int y = 0; y < H; y++) {
            for (int x = 0; x < W; x++) {
                float p = (float)frame[y * W + x] / 255.0f;
                float val = bg_white ? (1.0f - p) : p;
                img[y][x] = val;
                if (val > 0.5f) fg_count++;
            }
        }

        if (fg_count < 8) {
            payload[plen++] = (uint8_t)(bg_white << 7);
            payload[plen++] = 0;
            payload[plen++] = 0;
            continue;
        }

        // Separable 2D DST-I:
        // Pass 1: transform each row along X -> tmp[y][u]
        for (int y = 0; y < H; y++) {
            for (int u = 0; u < MAX_U; u++) {
                float acc = 0.0f;
                const float *row = img[y];
                const float *bu = sx[u];
                for (int x = 0; x < W; x++) acc += row[x] * bu[x];
                tmp[y][u] = acc * norm_x;
            }
        }

        // Pass 2: transform each u-column along Y -> coeff[v][u]
        int nmodes = 0;
        for (int v = 0; v < MAX_V; v++) {
            const float *bv = sy[v];
            for (int u = 0; u < MAX_U; u++) {
                float acc = 0.0f;
                for (int y = 0; y < H; y++) acc += tmp[y][u] * bv[y];
                float c = acc * norm_y;
                modes[nmodes].u = (uint8_t)(u + 1);
                modes[nmodes].v = (uint8_t)(v + 1);
                modes[nmodes].coeff = c;
                modes[nmodes].abs_c = fabsf(c);
                nmodes++;
            }
        }

        qsort(modes, nmodes, sizeof(Mode), cmp_mode);

        // Keep top max_m modes above tiny noise threshold
        float max_abs = modes[0].abs_c;
        int keep = 0;
        float min_keep = max_abs * 0.012f;
        for (int i = 0; i < max_m && i < nmodes; i++) {
            if (modes[i].abs_c < min_keep && i >= 12) break;
            keep++;
        }
        total_modes += keep;
        // Sort kept modes by (v, u) for optimal gzip compression + cache-friendly separable WASM IDST!
        for (int i = 1; i < keep; i++) {
            Mode key = modes[i];
            int j = i - 1;
            while (j >= 0 && (modes[j].v > key.v || (modes[j].v == key.v && modes[j].u > key.u))) {
                modes[j + 1] = modes[j];
                j--;
            }
            modes[j + 1] = key;
        }

        // Quantize scale to u16 (max_abs * 4096.0) and coeffs to i8 (-127..127)
        float scale = max_abs;
        if (scale < 1e-6f) scale = 1e-6f;
        uint32_t scale_q = (uint32_t)lroundf(scale * 4096.0f);
        if (scale_q > 65535) scale_q = 65535;
        if (scale_q < 1) scale_q = 1;
        float deq_scale = (float)scale_q / 4096.0f;

        payload[plen++] = (uint8_t)((bg_white << 7) | (keep & 0x7F));
        payload[plen++] = (uint8_t)(scale_q & 0xFF);
        payload[plen++] = (uint8_t)((scale_q >> 8) & 0xFF);

        // Store arrays separately (u[], v[], a[]) for much better gzip compression!
        for (int i = 0; i < keep; i++) payload[plen++] = modes[i].u;
        for (int i = 0; i < keep; i++) payload[plen++] = modes[i].v;
        for (int i = 0; i < keep; i++) {
            int q = (int)lroundf((modes[i].coeff / deq_scale) * 127.0f);
            if (q > 127) q = 127;
            if (q < -127) q = -127;
            payload[plen++] = (uint8_t)(int8_t)q;
        }

        // Spot-check IoU on every 40th frame
        if (fi % 40 == 0) {
            int inter = 0, uni = 0;
            for (int y = 0; y < H; y++) {
                for (int x = 0; x < W; x++) {
                    float rec = 0.0f;
                    for (int i = 0; i < keep; i++) {
                        int q = (int)(int8_t)payload[plen - keep + i];
                        float a = ((float)q / 127.0f) * deq_scale;
                        rec += a * sx[modes[i].u - 1][x] * sy[modes[i].v - 1][y];
                    }
                    int pred = rec > 0.45f;
                    int gt = img[y][x] > 0.5f;
                    if (pred && gt) inter++;
                    if (pred || gt) uni++;
                }
            }
            if (uni > 0) { sum_iou += (double)inter / (double)uni; valid_frames++; }
        }
    }
    offsets[actual_frames] = (uint32_t)plen;
    fclose(fin);
    if (actual_frames == 0) {
        fprintf(stderr, "Error: no complete frames read\n");
        free(offsets);
        free(payload);
        return 1;
    }

    uint32_t header_and_tbl = 16u + (actual_frames + 1u) * 4u;
    for (uint32_t i = 0; i <= actual_frames; i++) offsets[i] += header_and_tbl;

    FILE *fout = fopen(out_path, "wb");
    if (!fout) { perror("fopen out"); free(offsets); free(payload); return 1; }
    fwrite("BS01", 1, 4, fout);
    wr_u32(fout, fps);
    wr_u32(fout, actual_frames);
    uint8_t meta[4] = { MAX_U, MAX_V, (uint8_t)max_m, 0 };
    fwrite(meta, 1, 4, fout);
    for (uint32_t i = 0; i <= actual_frames; i++) wr_u32(fout, offsets[i]);
    fwrite(payload, 1, plen, fout);
    fclose(fout);

    fprintf(stderr, "Done! Wrote %s (%zu bytes raw, avg %.1f 2D sine modes/frame, sample IoU=%.3f)\n",
            out_path, (size_t)header_and_tbl + plen,
            (double)total_modes / (double)actual_frames,
            valid_frames > 0 ? sum_iou / valid_frames : 0.0);
    free(offsets);
    free(payload);
    return 0;
}

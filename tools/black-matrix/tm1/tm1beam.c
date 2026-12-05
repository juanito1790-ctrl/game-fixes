/* TrueMotion 1 (compression 8, deltaset 0, vectable 1) partial re-encoder / decoder.
 *
 *   tm1band dec W H stream.bin out.rgb555
 *   tm1band enc W H stream.bin target.rgb555 row out.bin [lambda]
 * Keeps the original stream bytes for rows < row and re-encodes rows row..H-1 towards target.
 * Search state tracks the six colour fields of the horizontal predictor separately; if every
 * output field stays inside 0..31 the packed 32-bit decoder result is identical to the
 * per-field sum, so the encoder knows exactly what the Saturn will draw.
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include "tables.h"

static const int16_t ydt1[8] = { 0, -2, 2, -6, 6, -12, 12, -12 };
static const int16_t cdt1[8] = { 0, -1, 1, -2, 3, -4, 5, -4 };
static uint32_t ytab[1024], ctab[1024];
static int CHW = 3;   /* weight of chroma error relative to luma (chroma errors persist down columns) */
static int8_t yf[1024][6], cf[1024][6];      /* per-field deltas: B0 G0 R0 B1 G1 R1 */
static uint8_t yend[1024], cend[1024];
static void build_tables(void) {
    int16_t ydt[8];
    for (int i = 0; i < 8; i++) { ydt[i] = ydt1[i] & 0xFFFE; ydt[i] /= 2; }
    const uint8_t *t = pc_tbl2;
    for (int i = 0; i < 1024; i += 4) {
        int len = *t++ / 2, j;
        for (j = 0; j < len; j++) {
            uint8_t dp = *t++; int p1 = dp >> 4, p2 = dp & 15;
            int lo = ydt[p1]; lo += lo * 32 + lo * 1024;
            int hi = ydt[p2]; hi += hi * 32 + hi * 1024;
            ytab[i + j] = 0xfffffffe & (uint32_t)((lo + hi * (1U << 16)) * 2);
            int b = cdt1[p2], r = cdt1[p1] * 1024, l2 = b + r;
            ctab[i + j] = 0xfffffffe & (uint32_t)((l2 + l2 * (1U << 16)) * 2);
            int8_t a = ydt[p1], c = ydt[p2];
            int8_t y6[6] = { a, a, a, c, c, c }; memcpy(yf[i + j], y6, 6);
            int8_t c6[6] = { (int8_t)cdt1[p2], 0, (int8_t)cdt1[p1], (int8_t)cdt1[p2], 0, (int8_t)cdt1[p1] }; memcpy(cf[i + j], c6, 6);
        }
        ytab[i + j - 1] |= 1; ctab[i + j - 1] |= 1;
        yend[i + j - 1] = cend[i + j - 1] = 1;
    }
}

static int W, H, PW;
typedef struct { uint8_t type, out, rowstart; int pair; } App;
static App *apps; static int NA, *rowapp;
static void schedule(void) {
    apps = malloc(sizeof(App) * W * H); rowapp = malloc(sizeof(int) * (H + 1)); NA = 0;
    for (int y = 0; y < H; y++) {
        rowapp[y] = NA;
        for (int x = 0; x < PW; x++) {
            int p = y * PW + x;
            if ((y & 3) == 0 || (y & 3) == 2) apps[NA++] = (App){0, 0, 0, p};
            apps[NA++] = (App){1, 1, 0, p};
        }
        apps[rowapp[y]].rowstart = 1;
    }
    rowapp[H] = NA;
}

/* ---------------- reference decoder ---------------- */
typedef struct { const uint8_t *s; int n, pos, idx; } Rd;
static int rd_next(Rd *r) { int v = r->pos < r->n ? r->s[r->pos] : 0; r->pos++; return v * 4; }
static uint32_t rd_apply(Rd *r, const uint32_t *tab, uint32_t h) {
    uint32_t pp = tab[r->idx]; h += pp >> 1;
    if (pp & 1) {
        r->idx = rd_next(r);
        if (!r->idx) {
            r->idx = rd_next(r); pp = tab[r->idx]; h += (pp >> 1) * 5;
            if (pp & 1) r->idx = rd_next(r); else r->idx++;
        }
    } else r->idx++;
    return h;
}
static void decode(const uint8_t *s, int n, uint32_t *out, int stop_row, int *pos, int *idx, uint32_t *vert) {
    Rd r = { s, n, 0, 0 }; uint32_t h = 0;
    r.idx = rd_next(&r);
    memset(vert, 0, PW * 4);
    for (int k = 0; k < NA; k++) {
        App *a = &apps[k];
        if (stop_row >= 0 && a->pair / PW == stop_row) { *pos = r.pos; *idx = r.idx; return; }
        if (a->rowstart) h = 0;
        h = rd_apply(&r, a->type ? ytab : ctab, h);
        if (a->out) { int c = a->pair % PW; vert[c] += h; out[a->pair] = vert[c]; }
    }
    if (pos) *pos = r.pos;
}

/* ---------------- encoder ---------------- */
static int (*tgt)[6];        /* per pair target fields */
static uint32_t *vp;         /* committed vertical predictor, packed exactly as the decoder */
static double lambda = 2.0;
typedef struct { uint32_t p; int f[6]; } Hs;   /* packed (exact) + per-field (wrap check) */
static const uint32_t *ptab_y = ytab, *ptab_c = ctab;
static inline void hadd2(Hs *h, int type, int i, int mul) {
    const int8_t *d = type ? yf[i] : cf[i];
    h->p += ((type ? ytab : ctab)[i] >> 1) * (uint32_t)mul;
    for (int q = 0; q < 6; q++) h->f[q] += d[q] * mul;
}
static inline void hadd(Hs *h, const int8_t *d, int mul) { for (int i = 0; i < 6; i++) h->f[i] += d[i] * mul; }
static inline int fld(uint32_t v, int i) { static const int sh[6] = {0,5,10,16,21,26}; return (v >> sh[i]) & 31; }
static const int WGT[6] = { 1, 2, 1, 1, 2, 1 };
static inline long perr(int col, const Hs *h, int pair) {
    long e = 0; uint32_t o = vp[col] + h->p; int d[6];
    for (int i = 0; i < 6; i++) {
        int fw = fld(vp[col], i) + h->f[i];
        if (fw < 0 || fw > 31) e += 20000;              /* would wrap */
        d[i] = fld(o, i) - tgt[pair][i];
    }
    for (int q = 0; q < 6; q += 3) {                    /* per pixel: luma + two chroma differences */
        int yv = d[q] + 2 * d[q + 1] + d[q + 2];
        int cb = d[q] - d[q + 1], cr = d[q + 2] - d[q + 1];
        e += (yv * yv) / 4 + CHW * (cb * cb + cr * cr);
    }
    return e;
}
static int8_t yfirst[256][6]; static int nyfirst; static int yfq[256];
static int escq[2][256], nesc[2];   /* distinct first entries per table type (escape candidates) */
static long pend_fast(int k, const Hs *h) {          /* closed-form estimate: nearest Y step per pixel */
    if (k + 1 >= NA) return 0;
    App *b = &apps[k + 1]; int col = b->pair % PW, pair = b->pair;
    static const int S[7] = { 0, -1, 1, -3, 3, -6, 6 };
    long e = 0;
    for (int q = 0; q < 6; q += 3) {
        int v[3], best = 1 << 30;
        for (int i = 0; i < 3; i++) v[i] = fld(vp[col], q + i) + h->f[q + i];
        for (int si = 0; si < 7; si++) {
            int s = S[si], ee = 0, d[3], bad = 0;
            for (int i = 0; i < 3; i++) { int x = v[i] + s; if (x < 0 || x > 31) bad = 1; d[i] = x - tgt[pair][q + i]; }
            int yv = d[0] + 2 * d[1] + d[2], cb = d[0] - d[1], cr = d[2] - d[1];
            ee = (yv * yv) / 4 + CHW * (cb * cb + cr * cr) + (bad ? 20000 : 0);
            if (ee < best) best = ee;
        }
        e += best;
    }
    return e;
}
static long pend_best(int k, const Hs *h) {          /* best single plain Y step for the pair after a C app */
    if (k + 1 >= NA) return 0;
    App *b = &apps[k + 1]; long best = 1L << 40;
    for (int q = 0; q < nyfirst; q++) { Hs t = *h; hadd2(&t, 1, yfq[q], 1); long e = perr(b->pair % PW, &t, b->pair); if (e < best) best = e; }
    return best;
}
static inline const int8_t *fd(int type, int i) { return type ? yf[i] : cf[i]; }
static inline int isend(int type, int i) { return type ? yend[i] : cend[i]; }

/* simulate group g from entry j0 on apps k.. ; returns error; *used = apps consumed */
static long sim_group(int g, int j0, int k, Hs h, int *used, Hs *hout) {
    long e = 0; int j = j0, n = 0;
    for (; k < NA; j++, k++) {
        App *a = &apps[k];
        if (a->rowstart) memset(&h, 0, sizeof h);
        hadd2(&h, a->type, g * 4 + j, 1); n++;
        if (a->out) e += perr(a->pair % PW, &h, a->pair);
        if (isend(a->type, g * 4 + j)) { if (!a->out) e += pend_best(k, &h); break; }
    }
    *used = n; if (hout) *hout = h; return e;
}

/* ===================== beam search encoder ===================== */
typedef struct {
    int parent;          /* node index in previous step, -1 for root */
    Hs h;
    int16_t g; int8_t j, esc;   /* current group (-1 = must fetch), entry, escape allowed */
    uint8_t nb, by[3];   /* bytes emitted at this step */
    uint32_t out;        /* output pair value if app outputs */
    double cost, rank;
} Node;
static Node *pool; static int npool, pcap;
static int newnode(void) { if (npool >= pcap) { pcap = pcap * 2 + 4096; pool = realloc(pool, sizeof(Node) * pcap); } return npool++; }

static int BEAM = 12, PER = 24, ESCK = 8; static double ROWP = 60;
static int canon[2][256];
static void build_canon(void) {
    for (int t = 0; t < 2; t++) for (int b = 0; b < 256; b++) {
        canon[t][b] = b;
        if (b == 0) continue;
        for (int c = 1; c < b; c++) {
            const int8_t *x = t ? yf[c * 4] : cf[c * 4], *y = t ? yf[b * 4] : cf[b * 4];
            if (!memcmp(x, y, 6) && isend(t, c * 4) == isend(t, b * 4)) { canon[t][b] = c; break; }
        }
    }
}
static void nth_keep(int *a, int n, int k) {   /* move the k lowest-rank entries to the front */
    int lo = 0, hi = n - 1;
    while (lo < hi) {
        double piv = pool[a[(lo + hi) / 2]].rank; int i = lo, j = hi;
        while (i <= j) { while (pool[a[i]].rank < piv) i++; while (pool[a[j]].rank > piv) j--; if (i <= j) { int t = a[i]; a[i] = a[j]; a[j] = t; i++; j--; } }
        if (k - 1 <= j) hi = j; else if (k - 1 >= i) lo = i; else break;
    }
}
static int cmp_rank(const void *a, const void *b) {
    double x = pool[*(const int *)a].rank, y = pool[*(const int *)b].rank; return x < y ? -1 : x > y;
}

/* expand node `pi` at app k into candidate list */
static void push(int *cand, int *nc, int ccap, Node *nd) {
    if (*nc >= ccap) return;
    int id = newnode(); pool[id] = *nd; cand[(*nc)++] = id;
}
static void finish_app(Node *nd, App *a, int k) {
    if (a->out) {
        uint32_t o = vp[a->pair % PW] + nd->h.p; nd->out = o;
        nd->cost += perr(a->pair % PW, &nd->h, a->pair);
        nd->rank = nd->cost;
    } else nd->rank = nd->cost + pend_fast(k, &nd->h);
}
/* apply entry (g,j) of `base` at app k, branching on escape at group ends */
static void apply_entry(Node base, App *a, int k, int *cand, int *nc, int ccap, int local_lo) {
    int ei = base.g * 4 + base.j;
    hadd2(&base.h, a->type, ei, 1);
    if (!isend(a->type, ei)) { base.j++; finish_app(&base, a, k); push(cand, nc, ccap, &base); return; }
    /* plain end */
    Node p = base; p.g = -1; p.esc = 1; finish_app(&p, a, k); push(cand, nc, ccap, &p);
    if (!base.esc) return;
    /* pre-screen escapes: distance between needed field change and 5 x step, keep the best ESCK */
    int col = a->out ? a->pair % PW : apps[k + 1].pair % PW, pr = a->out ? a->pair : apps[k + 1].pair;
    int need[6];
    for (int i = 0; i < 6; i++) need[i] = tgt[pr][i] - (fld(vp[col], i) + p.h.f[i]);
    int sc[256], ord[256], ne = nesc[a->type];
    for (int u = 0; u < ne; u++) {
        const int8_t *d = a->type ? yf[escq[a->type][u]] : cf[escq[a->type][u]];
        int t = 0;
        if (a->type) for (int i = 0; i < 6; i++) t += abs(need[i] - 5 * d[i]);
        else { /* chroma: compare B-G and R-G changes */
            for (int q = 0; q < 6; q += 3) t += abs((need[q] - need[q+1]) - 5 * d[q]) + abs((need[q+2] - need[q+1]) - 5 * d[q+2]); }
        sc[u] = t; ord[u] = u;
    }
    int K = ne < ESCK ? ne : ESCK;
    for (int x = 0; x < K; x++) { int m = x; for (int y = x + 1; y < ne; y++) if (sc[ord[y]] < sc[ord[m]]) m = y; int tt = ord[x]; ord[x] = ord[m]; ord[m] = tt; }
    for (int uu = 0; uu < K; uu++) {
        int u = ord[uu];
        int b2 = escq[a->type][u] / 4;
        Node e = base; hadd2(&e.h, a->type, b2 * 4, 5);
        e.cost += lambda * 2;
        if (e.nb <= 1) { e.by[e.nb++] = 0; e.by[e.nb++] = b2; } else continue;
        if (isend(a->type, b2 * 4)) { e.g = -1; e.esc = 0; } else { e.g = b2; e.j = 1; e.esc = 1; }
        finish_app(&e, a, k); push(cand, nc, ccap, &e);
    }
    (void)local_lo;
}

int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: tm1beam dec|enc ...\n"); return 1; }
    W = atoi(argv[2]); H = atoi(argv[3]); PW = W / 2;
    build_tables(); schedule(); build_canon();
    nyfirst = 0;
    for (int q = 0; q < 1024; q += 4) {
        int dup = 0;
        for (int t = 0; t < nyfirst; t++) if (!memcmp(yfirst[t], yf[q], 6)) { dup = 1; break; }
        if (!dup) { yfq[nyfirst] = q; memcpy(yfirst[nyfirst++], yf[q], 6); }
    }
    for (int t = 0; t < 2; t++) { nesc[t] = 0;
        for (int q = 0; q < 1024; q += 4) { int dup = 0;
            for (int u = 0; u < nesc[t]; u++) if (!memcmp(t ? yf[escq[t][u]] : cf[escq[t][u]], t ? yf[q] : cf[q], 6)) { dup = 1; break; }
            if (!dup) escq[t][nesc[t]++] = q; } }
    FILE *f = fopen(argv[4], "rb"); fseek(f, 0, SEEK_END); int n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *s = malloc(n + 16); if (fread(s, 1, n, f) != (size_t)n) return 1; fclose(f); memset(s + n, 0, 16);
    uint32_t *outp = calloc(PW * H, 4), *vert = calloc(PW, 4);
    if (!strcmp(argv[1], "dec")) {
        decode(s, n, outp, -1, NULL, NULL, vert);
        FILE *g = fopen(argv[5], "wb");
        for (int p = 0; p < PW * H; p++) { uint16_t a = outp[p] & 0x7fff, b = (outp[p] >> 16) & 0x7fff; fwrite(&a, 2, 1, g); fwrite(&b, 2, 1, g); }
        fclose(g); return 0;
    }
    /* modes:
     *   enc   W H stream target row out [lambda beam per]             rows row..H-1
     *   trans W H stream target row nrows out [lambda beam per]       rows row..row+nrows-1, prints state
     *   tail  W H target startrow g j esc out [lambda beam per]       rows startrow..H-1, vert = target row above
     */
    int mode = !strcmp(argv[1], "enc") ? 0 : !strcmp(argv[1], "trans") ? 1 : 2;
    int ai = mode == 2 ? 5 : 6;   /* index of first numeric arg after target */
    const char *tpath = mode == 2 ? argv[4] : argv[5];
    int row = atoi(argv[ai]);
    int nrows = 0, gs = 0, js = 0, es = 1; const char *opath;
    if (mode == 0) { opath = argv[ai + 1]; ai += 2; }
    else if (mode == 1) { nrows = atoi(argv[ai + 1]); opath = argv[ai + 2]; ai += 3; }
    else { gs = atoi(argv[ai + 1]); js = atoi(argv[ai + 2]); es = atoi(argv[ai + 3]); opath = argv[ai + 4]; ai += 5; }
    if (argc > ai) lambda = atof(argv[ai]);
    if (argc > ai + 1) BEAM = atoi(argv[ai + 1]);
    if (argc > ai + 2) PER = atoi(argv[ai + 2]);
    if (getenv("TM1CHW")) CHW = atoi(getenv("TM1CHW"));
    if (getenv("TM1ESCK")) ESCK = atoi(getenv("TM1ESCK"));
    if (getenv("TM1ROWP")) ROWP = atof(getenv("TM1ROWP"));
    uint16_t *img = malloc(W * H * 2);
    f = fopen(tpath, "rb"); if (fread(img, 2, W * H, f) != (size_t)(W * H)) return 1; fclose(f);
    tgt = malloc(sizeof(int[6]) * PW * H);
    for (int p = 0; p < PW * H; p++)
        for (int q = 0; q < 2; q++) { uint16_t v = img[2 * p + q]; tgt[p][3*q] = v & 31; tgt[p][3*q+1] = (v >> 5) & 31; tgt[p][3*q+2] = (v >> 10) & 31; }
    int pos = 0, idx = 0, g0, j0, esc0 = 1;
    uint8_t *o = malloc(n + W * H * 3 + 64); int no = 0;
    if (mode == 2) {
        for (int c = 0; c < PW; c++) vert[c] = img[2 * ((row - 1) * PW + c)] | ((uint32_t)img[2 * ((row - 1) * PW + c) + 1] << 16);
        g0 = gs; j0 = js; esc0 = es;
    } else {
        decode(s, n, outp, row, &pos, &idx, vert);
        memcpy(o, s, pos); no = pos; g0 = idx / 4; j0 = idx % 4;
    }
    vp = vert;
    int yend = mode == 1 ? row + nrows : H;
    int ccap = 1 << 20; int *cand = malloc(sizeof(int) * ccap), *beam = malloc(sizeof(int) * 4096), nbeam;
    for (int y = row; y < yend; y++) {
        npool = 0;
        int r0 = newnode(); Node *rt = &pool[r0];
        memset(rt, 0, sizeof *rt); rt->parent = -1; rt->g = g0; rt->j = j0; rt->esc = esc0;
        beam[0] = r0; nbeam = 1;
        for (int k = rowapp[y]; k < rowapp[y + 1]; k++) {
            App *a = &apps[k];
            int nc = 0;
            for (int bi = 0; bi < nbeam; bi++) {
                Node base = pool[beam[bi]];
                base.parent = beam[bi]; base.nb = 0; base.out = 0;
                if (k == rowapp[y]) memset(&base.h, 0, sizeof base.h);
                int start = nc;
                if (base.g < 0) {
                    int lo = base.esc ? 1 : 0;
                    int rs[256], rn[256];
                    for (int b = 0; b < 256; b++) rs[b] = -1;
                    for (int b = lo; b < 256; b++) {
                        int cb = canon[a->type][b];
                        if (cb != b && cb >= lo && rs[cb] >= 0) {
                            /* same first step as an already scored group: copy its children */
                            for (int q = 0; q < rn[cb] && nc < ccap; q++) {
                                Node c2 = pool[cand[rs[cb] + q]];
                                c2.by[0] = b; if (c2.g == cb) c2.g = b;
                                int id = newnode(); pool[id] = c2; cand[nc++] = id;
                            }
                            continue;
                        }
                        Node c = base; c.g = b; c.j = 0; c.esc = 1; c.by[c.nb++] = b;
                        rs[b] = nc;
                        apply_entry(c, a, k, cand, &nc, ccap, lo);
                        rn[b] = nc - rs[b];
                    }
                } else apply_entry(base, a, k, cand, &nc, ccap, 0);
                int m = nc - start;
                if (m > PER) { nth_keep(cand + start, m, PER); nc = start + PER; }
            }
            if (k == rowapp[y + 1] - 1 && ROWP > 0)   /* end rows on a group boundary: next row starts free */
                for (int c = 0; c < nc; c++) { Node *x = &pool[cand[c]]; if (!(x->g < 0 && x->esc)) x->rank += ROWP; }
            if (mode == 1 && y == yend - 1 && k == rowapp[y + 1] - 1)   /* sync row: end in the canonical state */
                for (int c = 0; c < nc; c++) { Node *x = &pool[cand[c]]; if (!(x->g < 0 && x->esc)) x->rank += 1e7; }
            if (nc > BEAM * 4) { nth_keep(cand, nc, BEAM * 4); nc = BEAM * 4; }
            qsort(cand, nc, sizeof(int), cmp_rank);
            nbeam = 0;
            for (int c = 0; c < nc && nbeam < BEAM; c++) {
                Node *x = &pool[cand[c]]; int dup = 0;
                for (int q = 0; q < nbeam; q++) { Node *z = &pool[beam[q]];
                    if (z->h.p == x->h.p && z->g == x->g && z->j == x->j && z->esc == x->esc && z->cost == x->cost) { dup = 1; break; } }
                if (!dup) beam[nbeam++] = cand[c];
            }
        }
        int best = beam[0];
        if (mode == 1 && y == yend - 1)
            for (int q = 0; q < nbeam; q++) if (pool[beam[q]].g < 0 && pool[beam[q]].esc) { best = beam[q]; break; }
        int len = 0; for (int x = best; x >= 0; x = pool[x].parent) len++;
        int *path = malloc(sizeof(int) * len); int t = len;
        for (int x = best; x >= 0; x = pool[x].parent) path[--t] = x;
        for (int q = 1; q < len; q++) {
            Node *x = &pool[path[q]];
            for (int b = 0; b < x->nb; b++) o[no++] = x->by[b];
            App *a = &apps[rowapp[y] + q - 1];
            if (a->out) { vp[a->pair % PW] = x->out; if (getenv("TM1DBG")) outp[a->pair] = x->out; }
        }
        free(path);
        g0 = pool[best].g; j0 = pool[best].j; esc0 = pool[best].esc;
    }
    if (mode == 1) {
        /* exact? compare the last encoded row with the target fields */
        int maxd = 0, y = yend - 1;
        for (int c = 0; c < PW; c++) for (int i = 0; i < 6; i++) { int d = abs(fld(vp[c], i) - tgt[y * PW + c][i]); if (d > maxd) maxd = d; }
        printf("%d %d %d %d\n", g0, j0, esc0, maxd);
    } else {
        if (g0 < 0) o[no++] = 1;
        o[no++] = 1; o[no++] = 1; o[no++] = 1;
    }
    if (getenv("TM1DBG")) { FILE *d = fopen(getenv("TM1DBG"), "wb");
        for (int p = 0; p < PW * H; p++) { uint16_t a = outp[p] & 0x7fff, b = (outp[p] >> 16) & 0x7fff; fwrite(&a, 2, 1, d); fwrite(&b, 2, 1, d); } fclose(d); }
    FILE *g2 = fopen(opath, "wb"); fwrite(o, 1, no, g2); fclose(g2);
    fprintf(stderr, "prefix %d new %d\n", pos, no);
    return 0;
}

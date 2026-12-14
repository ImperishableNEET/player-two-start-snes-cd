// "SNES-CD" demo: one disc, five scenes, synced to a Red Book soundtrack.
// Runs on the Player Two Start SNES-CD accelerator (R3000 @ 21.477 MHz), contract v1.
#include "pts_cd.h"
#include "assets.h"

#define W 320
#define H 224
#define CMD_BLIT 3
#define CMD_FLIP 4
#define CMD_TRI 10
#define CMD_CD_PLAY 11
#define CMD_COMPOSE 15
#define CMD_INDEXED 17
#define CMD_RASTER 18
#define CMD_TARGET 19
#define CMD_DISPLAY 20

typedef int32_t fx;
static uint8_t fb[W * H] __attribute__((aligned(4)));
static uint32_t dl[128 * 9] __attribute__((aligned(4)));
static int32_t tri[15] __attribute__((aligned(4)));
static uint8_t pal_work[768] __attribute__((aligned(4)));
static unsigned dn, last_flip;

static inline uint32_t A(const void *p) { return (uint32_t)(uintptr_t)p; }
static inline int32_t isin(int a) { return sin_tab[a & 1023]; }
static inline int32_t icos(int a) { return sin_tab[(a + 256) & 1023]; }
static inline int32_t mul14(int32_t a, int32_t b) { return (int32_t)(((int64_t)a * b) >> 14); }
static inline int32_t mul16(int32_t a, int32_t b) { return (int32_t)(((int64_t)a * b) >> 16); }
static inline int iabs(int a) { return a < 0 ? -a : a; }
static inline int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

static void submit(unsigned command, const uint32_t *args, unsigned count) {
    for (unsigned i = 0; i < count; ++i) PTS_MMIO[PTS_ARG + i] = args[i];
    PTS_MMIO[PTS_COMMAND] = command;
}
static void rflush(void) {
    if (!dn) return;
    const uint32_t a[2] = {A(dl), dn};
    submit(CMD_RASTER, a, 2);
    dn = 0;
}
static void rop(uint32_t mode, uint8_t *dst, const uint8_t *tex, const uint8_t *lut, unsigned n,
                uint32_t u, uint32_t v, uint32_t du, uint32_t dv) {
    uint32_t *d = dl + dn * 9;
    d[0] = mode; d[1] = A(dst); d[2] = A(tex); d[3] = A(lut); d[4] = n;
    d[5] = u; d[6] = v; d[7] = du; d[8] = dv;
    if (++dn == 128) rflush();
}

// Scale a palette toward a colour: k = 0 keeps it, 256 replaces it.
static const uint8_t *tint(const uint8_t *pal, int r, int g, int b, int k) {
    if (k <= 0) return pal;
    if (k > 256) k = 256;
    for (unsigned i = 0; i < 768; i += 3) {
        pal_work[i] = (uint8_t)(pal[i] + (((r - pal[i]) * k) >> 8));
        pal_work[i + 1] = (uint8_t)(pal[i + 1] + (((g - pal[i + 1]) * k) >> 8));
        pal_work[i + 2] = (uint8_t)(pal[i + 2] + (((b - pal[i + 2]) * k) >> 8));
    }
    return pal_work;
}
static void present_indexed(const uint8_t *pal) {
    rflush();
    const uint32_t a[4] = {A(fb), A(pal), W, H};
    submit(CMD_INDEXED, a, 4);
}
static void blit(const uint16_t *src, unsigned sw, unsigned sh, int x, int y, unsigned dw, unsigned dh,
                 unsigned flags, unsigned angle) {
    const uint32_t a[9] = {A(src), sw, sh, (uint32_t)x, (uint32_t)y, dw, dh, flags, angle};
    submit(CMD_BLIT, a, 9);
}
static void flip(void) {
    while ((uint32_t)(PTS_MMIO[PTS_FRAME] - last_flip) < 2) PTS_MMIO[PTS_WAIT] = 0;
    PTS_MMIO[PTS_COMMAND] = CMD_FLIP;
    last_flip = PTS_MMIO[PTS_FRAME];
}

// ------------------------------------------------------------------ text
static int slen(const char *s) { int n = 0; while (s[n]) ++n; return n; }
static int text_width(const char *s) {
    int w = 0;
    for (; *s; ++s) w += font_w[(*s - 32) & 127] - 2;
    return w;
}
// Draws up to `count` characters; scale 1 or 2.
static void text(const char *s, int x, int y, int count, int scale) {
    for (; *s && count-- > 0; ++s) {
        const unsigned c = (unsigned)(*s - 32);
        if (c < 95 && *s != ' ') {
            const unsigned w = font_w[c];
            blit(font_px + font_off[c], w, FONT_H, x, y, w * scale, FONT_H * scale, 1, 0);
        }
        x += (font_w[c < 95 ? c : 0] - 2) * scale;
    }
}
static void text_center(const char *s, int y, int count, int scale) {
    text(s, (W - text_width(s) * scale) / 2, y, count, scale);
}
// Caption card: a title and a detail line that type in and later slide away.
static void caption(const char *title, const char *detail, int ms, int dur) {
    if (ms < 0 || ms > dur) return;
    const int shown = ms / 28;
    int x = 10;
    if (ms > dur - 400) x -= (ms - (dur - 400)) * 340 / 400;
    text(title, x, 188, shown, 1);
    text(detail, x, 203, shown - slen(title), 1);
}

// ------------------------------------------------------------------ scene: title
static void space_background(int fade_black, int flash) {
    const uint8_t *p = flash > 0 ? tint(space_pal, 255, 255, 255, flash) : tint(space_pal, 0, 0, 0, fade_black);
    rflush();
    const uint32_t a[4] = {A(space_bg), A(p), W, H};
    submit(CMD_INDEXED, a, 4);
}
// Draw a textured square (the disc) spinning about its axis and tilted toward the viewer.
static void disc(int cx, int cy, int radius, int spin, int tilt, int z0) {
    static const int cu[4] = {0, 128, 128, 0}, cv[4] = {0, 0, 128, 128};
    static const int px[4] = {-1, 1, 1, -1}, py[4] = {-1, -1, 1, 1};
    int sx[4], sy[4], q[4];
    for (int i = 0; i < 4; ++i) {
        // rotate corner in the disc plane
        const int32_t x = px[i] * icos(spin) - py[i] * isin(spin);   // Q14
        const int32_t y = px[i] * isin(spin) + py[i] * icos(spin);
        // tilt about the horizontal axis: y goes into depth
        const int32_t yy = mul14(y, icos(tilt));
        const int32_t zz = mul14(y, isin(tilt));
        const int32_t z = z0 + zz;                                     // Q14 units, z0 ~ 3.0
        sx[i] = cx + (int)((x * radius * 3) / z);
        sy[i] = cy + (int)((yy * radius * 3) / z);
        q[i] = (int)((1 << 30) / z);                                 // 16.16 reciprocal depth (scaled)
    }
    static const int idx[2][3] = {{0, 1, 2}, {0, 2, 3}};
    for (int f = 0; f < 2; ++f) {
        for (int k = 0; k < 3; ++k) {
            const int i = idx[f][k];
            tri[k * 5 + 0] = sx[i] << 16; tri[k * 5 + 1] = sy[i] << 16;
            tri[k * 5 + 2] = cu[i] << 16; tri[k * 5 + 3] = cv[i] << 16;
            tri[k * 5 + 4] = q[i];
        }
        const uint32_t a[5] = {A(tri), A(disc_tex), 128, 128, 3};
        submit(CMD_TRI, a, 5);
    }
}
static void scene_title(int ms) {
    space_background(ms < 1200 ? 256 - ms * 256 / 1200 : 0, 0);
    const int z = ms < 2200 ? 3 * 16384 + (2200 - ms) * 40 : 3 * 16384;
    disc(160, 72, 58, ms / 6, 200 - (ms < 2200 ? 0 : clampi((ms - 2200) / 30, 0, 90)) + isin(ms / 9) / 1200, z);
    if (ms > 2400) {
        const int t = clampi(ms - 2400, 0, 700);
        const int y = 126 - (700 - t) * (700 - t) / 2900;              // drop in with an ease-out
        const int lw = LOGO_W * 9 / 10, lh = LOGO_H * 9 / 10;
        blit(logo_tex, LOGO_W, LOGO_H, (W - lw) / 2, y, lw, lh, 1, 0);
    }
    if (ms > 3600) text_center("The CD add-on that never shipped.", 178, (ms - 3600) / 30, 1);
    if (ms > 5200) text_center("1992  /  21.477 MHz  /  CD-quality sound", 196, (ms - 5200) / 24, 1);
}

// ------------------------------------------------------------------ scene: flight
#define HORIZON 66
static void scene_flight(int ms) {
    const int t = ms;
    const int yaw = 128 + isin(t / 22) / 160 + t / 40;                 // 1024 per turn
    const int bank = -icos(t / 22) / 1300;                             // follows the yaw rate
    const int32_t cs = icos(yaw), sn = isin(yaw);
    static int32_t camx, camy; static int flast = -1;
    if (flast < 0 || ms < flast) { camx = 40 << 16; camy = 90 << 16; flast = ms; }
    const int dt = ms - flast; flast = ms;
    camx += mul14(cs, dt * 4000); camy += mul14(sn, dt * 4000);
    const int height = 18 + isin(t / 13) / 4000;
    const uint32_t mode_g = 1 | (8u << 8) | (8u << 12);
    const uint32_t mode_s = 1 | (8u << 8) | (6u << 12);
    // sky: 64-row texture stretched over the rows above the horizon, scrolling with yaw
    for (int y = 0; y < HORIZON; ++y) {
        const int row = y * 64 / HORIZON;
        rop(mode_s, fb + y * W, flight_sky, flight_fog, W, (uint32_t)(yaw * 40960), (uint32_t)row << 16, 1 << 15, 0);
    }
    // ground: one perspective span per row
    for (int y = HORIZON; y < H; ++y) {
        const int dy = y - HORIZON + 1;
        const int32_t step = (height << 16) / dy;                     // texels per pixel, 16.16
        const int32_t dist = step * 160;                               // distance along the view axis
        const int32_t du = mul14(-sn, step), dv = mul14(cs, step);
        const int32_t u0 = camx + mul14(cs, dist) - du * 160;
        const int32_t v0 = camy + mul14(sn, dist) - dv * 160;
        const int fog = clampi((dist >> 16) / 14 - 1, 0, 31);
        rop(mode_g, fb + y * W, flight_ground, flight_fog + fog * 256, W, (uint32_t)u0, (uint32_t)v0,
            (uint32_t)du, (uint32_t)dv);
    }
    const int flash = ms < 350 ? (350 - ms) * 256 / 350 : 0;
    const int fade = ms > 15650 ? (ms - 15650) * 256 / 350 : 0;
    present_indexed(flash ? tint(flight_pal, 255, 255, 255, flash) : tint(flight_pal, 0, 0, 0, fade));
    // ship and its shadow
    const int bob = isin(t / 5) / 2600;
    const int sx = 160 - SHIP_W + bank * 2;
    blit(shadow_tex, SHIP_W, 10, sx + 8 - bank, 204, SHIP_W * 2 - 16, 12, 1, 0);
    blit(ship_tex, SHIP_W, SHIP_H, sx, 146 + bob, SHIP_W * 2, SHIP_H * 2, 1 | 4, (unsigned)(bank & 255));
    caption("PERSPECTIVE GROUND PLANE", "One textured span per line, with distance haze", ms - 1500, 6500);
}

// ------------------------------------------------------------------ scene: corridor
static const char map[16][17] = {
    "1112111111112111",
    "1..............1",
    "1..............1",
    "1..3343332334..1",
    "1..3222222223..1",
    "1..4222222224..1",
    "1..3222222223..1",
    "1..2222222222..1",
    "1..3222222223..1",
    "1..3222222223..1",
    "1..4222222224..1",
    "1..3222222223..1",
    "1..3334332433..1",
    "1..............1",
    "1..............1",
    "1112111111112111",
};
static inline int cell(int x, int y) {
    if ((unsigned)x > 15 || (unsigned)y > 15) return 1;
    const char c = map[y][x];
    return c == '.' ? 0 : c - '0';
}
// Camera path: the outer ring of the maze, as a closed loop of 52 cells.
static void corridor_camera(int ms, int32_t *px, int32_t *py, int *yaw) {
    const int32_t loop = 48 << 16;
    const int32_t p = (int32_t)((ms * 200) % loop);                    // 16.16 cells along the loop
    static const int dirs[4] = {0, 256, 512, 768};
    const int side = (p >> 16) / 12;
    const int32_t along = p - (side * 12 << 16);
    const int32_t lo = 2 << 16, hi = 14 << 16;
    switch (side) {
        case 0: *px = lo + along; *py = lo; break;
        case 1: *px = hi; *py = lo + along; break;
        case 2: *px = hi - along; *py = hi; break;
        default: *px = lo; *py = hi - along; break;
    }
    // ease the heading through each corner over 1.5 cells either side
    int heading = dirs[side];
    const int32_t ease = 3 << 15;
    const int32_t to_end = (12 << 16) - along;
    if (to_end < ease) heading += (int)((128 * (int64_t)(ease - to_end)) / ease);
    if (along < ease) heading -= (int)((128 * (int64_t)(ease - along)) / ease);
    *yaw = heading + isin(ms / 7) / 1100;
}
static int16_t wtop[W], wbot[W], wcount[W], wfog[W], wtex[W];
static int32_t wv[W], wstep[W];
static int16_t pmax[W], pmin[W], smin[W], smax[W];
static void scene_corridor(int ms) {
    int32_t posx, posy; int yaw;
    corridor_camera(ms, &posx, &posy, &yaw);
    const int32_t dirx = icos(yaw), diry = isin(yaw);                  // Q14
    const int32_t plx = mul14(-diry, 11000), ply = mul14(dirx, 11000); // FOV plane, Q14
    const int32_t r0x = dirx - plx, r0y = diry - ply, r1x = dirx + plx, r1y = diry + ply;
    // 1. cast one ray per column
    for (int x = 0; x < W; ++x) {
        const int32_t camx = (x * 2 * 16384) / W - 16384;
        const int32_t rx = dirx + mul14(plx, camx), ry = diry + mul14(ply, camx);
        int mx = posx >> 16, my = posy >> 16;
        const int32_t ddx = rx ? (int32_t)((1 << 30) / iabs(rx)) : 0x7fffffff;   // 16.16
        const int32_t ddy = ry ? (int32_t)((1 << 30) / iabs(ry)) : 0x7fffffff;
        int stx, sty; int32_t sdx, sdy;
        if (rx < 0) { stx = -1; sdx = mul16(posx - (mx << 16), ddx); }
        else { stx = 1; sdx = mul16(((mx + 1) << 16) - posx, ddx); }
        if (ry < 0) { sty = -1; sdy = mul16(posy - (my << 16), ddy); }
        else { sty = 1; sdy = mul16(((my + 1) << 16) - posy, ddy); }
        int side = 0, hit = 0;
        for (int step = 0; step < 40 && !hit; ++step) {
            if (sdx < sdy) { sdx += ddx; mx += stx; side = 0; }
            else { sdy += ddy; my += sty; side = 1; }
            hit = cell(mx, my);
        }
        wcount[x] = 0; wtop[x] = 112; wbot[x] = 112;
        if (!hit) continue;
        int32_t perp = side == 0 ? sdx - ddx : sdy - ddy;
        if (perp < 2000) perp = 2000;
        const int line = (int)((200 << 16) / perp);
        const int32_t wallx = side == 0 ? posy + mul14(perp, ry) : posx + mul14(perp, rx);
        int texx = ((wallx & 0xffff) * 64) >> 16;
        if ((side == 0 && rx < 0) || (side == 1 && ry > 0)) texx = 63 - texx;
        int top = 112 - line / 2, bottom = top + line;
        const int32_t vstep = (64 << 16) / (line ? line : 1);
        int32_t v = 0;
        if (top < 0) { v = -top * vstep; top = 0; }
        if (bottom > H) bottom = H;
        if (bottom <= top) continue;
        wtop[x] = (int16_t)top; wbot[x] = (int16_t)bottom; wcount[x] = (int16_t)(bottom - top);
        wfog[x] = (int16_t)clampi((perp >> 14) + side * 3, 0, 31);
        wtex[x] = (int16_t)((hit - 1) * 4096 + texx * 64); wv[x] = v; wstep[x] = vstep;
    }
    // 2. visible floor and ceiling extents per row, from prefix and suffix extremes
    for (int x = 0; x < W; ++x) {
        pmin[x] = (int16_t)(x ? (wbot[x] < pmin[x - 1] ? wbot[x] : pmin[x - 1]) : wbot[0]);
        pmax[x] = (int16_t)(x ? (wtop[x] > pmax[x - 1] ? wtop[x] : pmax[x - 1]) : wtop[0]);
    }
    for (int x = W - 1; x >= 0; --x) {
        smin[x] = (int16_t)(x < W - 1 ? (wbot[x] < smin[x + 1] ? wbot[x] : smin[x + 1]) : wbot[x]);
        smax[x] = (int16_t)(x < W - 1 ? (wtop[x] > smax[x + 1] ? wtop[x] : smax[x + 1]) : wtop[x]);
    }
    const uint32_t mode_f = 1 | (6u << 8) | (6u << 12);
    int lf = W, rf = -1;                                               // floor rows grow outward as y rises
    for (int y = 112; y < H; ++y) {
        while (lf > 0 && pmin[lf - 1] <= y) --lf;
        while (rf < W - 1 && smin[rf + 1] <= y) ++rf;
        if (lf > rf) continue;
        const int p = y - 111;
        const int32_t rowdist = (int32_t)((104 << 16) / (p * 2 - 1) * 2);
        const int32_t sx = mul14(rowdist, r1x - r0x) / W, sy = mul14(rowdist, r1y - r0y) / W;
        const int32_t fx0 = posx + mul14(rowdist, r0x) + sx * lf, fy0 = posy + mul14(rowdist, r0y) + sy * lf;
        const int fog = clampi((rowdist >> 14) - 1, 0, 31);
        rop(mode_f, fb + y * W + lf, corr_floor, corr_fog + fog * 256, (unsigned)(rf - lf + 1),
            (uint32_t)fx0 << 6, (uint32_t)fy0 << 6, (uint32_t)sx << 6, (uint32_t)sy << 6);
    }
    int lc = W, rc = -1;                                               // ceiling rows, upward from the horizon
    for (int y = 111; y >= 0; --y) {
        while (lc > 0 && pmax[lc - 1] > y) --lc;
        while (rc < W - 1 && smax[rc + 1] > y) ++rc;
        if (lc > rc) continue;
        const int p = 112 - y;
        const int32_t rowdist = (int32_t)((104 << 16) / (p * 2 - 1) * 2);
        const int32_t sx = mul14(rowdist, r1x - r0x) / W, sy = mul14(rowdist, r1y - r0y) / W;
        const int32_t fx0 = posx + mul14(rowdist, r0x) + sx * lc, fy0 = posy + mul14(rowdist, r0y) + sy * lc;
        const int fog = clampi((rowdist >> 14) - 1, 0, 31);
        rop(mode_f, fb + y * W + lc, corr_ceil, corr_fog + fog * 256, (unsigned)(rc - lc + 1),
            (uint32_t)fx0 << 6, (uint32_t)fy0 << 6, (uint32_t)sx << 6, (uint32_t)sy << 6);
    }
    // 3. walls over the top
    for (int x = 0; x < W; ++x)
        if (wcount[x])
            rop(0 | (6u << 8), fb + wtop[x] * W + x, corr_walls + wtex[x], corr_fog + wfog[x] * 256,
                (unsigned)wcount[x], (uint32_t)wv[x], 0, (uint32_t)wstep[x], 0);
    const int fadein = ms < 300 ? 256 - ms * 256 / 300 : 0;
    const int fadeout = ms > 15650 ? (ms - 15650) * 256 / 350 : 0;
    present_indexed(tint(corr_pal, 0, 0, 0, fadein + fadeout));
    caption("TEXTURE-MAPPED CORRIDOR", "Raycast walls, floors and ceilings at 320x224", ms - 1000, 6000);
}

// ------------------------------------------------------------------ scene: torus
#define TU 20
#define TV 10
static int32_t vx[TU * TV], vy[TU * TV], vz[TU * TV];       // Q12 model space
static int32_t nx[TU * TV], ny[TU * TV], nz[TU * TV];       // Q14 quad normals
static int32_t tx[TU * TV], ty[TU * TV], tz[TU * TV];
static int sxv[TU * TV], syv[TU * TV], qv[TU * TV];
static int16_t bucket_head[64], next_quad[TU * TV];
static void torus_init(void) {
    for (int i = 0; i < TU; ++i)
        for (int j = 0; j < TV; ++j) {
            const int u = i * 1024 / TU, v = j * 1024 / TV;
            const int32_t ring = 4096 + mul14(1720, icos(v));
            const int k = i * TV + j;
            vx[k] = mul14(ring, icos(u)); vy[k] = mul14(ring, isin(u)); vz[k] = mul14(1720, isin(v));
            const int uc = u + 512 / TU, vc = v + 512 / TV;
            nx[k] = mul14(icos(vc), icos(uc)); ny[k] = mul14(icos(vc), isin(uc)); nz[k] = isin(vc);
        }
}
static void rotate(int32_t x, int32_t y, int32_t z, int a, int b, int32_t *ox, int32_t *oy, int32_t *oz) {
    // yaw about z, then pitch about x
    const int32_t x1 = mul14(x, icos(a)) - mul14(y, isin(a));
    const int32_t y1 = mul14(x, isin(a)) + mul14(y, icos(a));
    *ox = x1;
    *oy = mul14(y1, icos(b)) - mul14(z, isin(b));
    *oz = mul14(y1, isin(b)) + mul14(z, icos(b));
}
static void scene_torus(int ms) {
    const int flash = ms < 350 ? (350 - ms) * 256 / 350 : 0;
    space_background(0, flash);
    const int a = ms / 9, b = 150 + ms / 23;
    const int32_t zcam = 14000 + (ms < 1500 ? (1500 - ms) * 12 : 0);
    for (int k = 0; k < TU * TV; ++k) {
        int32_t x, y, z;
        rotate(vx[k], vy[k], vz[k], a, b, &x, &y, &z);
        z += zcam;
        tx[k] = x; ty[k] = y; tz[k] = z;
        sxv[k] = 160 + (int)((x * 190) / z);
        syv[k] = 104 + (int)((y * 190) / z);
        qv[k] = (int)((1 << 28) / z);
    }
    for (int i = 0; i < 64; ++i) bucket_head[i] = -1;
    for (int i = 0; i < TU; ++i)
        for (int j = 0; j < TV; ++j) {
            const int k = i * TV + j;
            const int k1 = ((i + 1) % TU) * TV + j, k2 = ((i + 1) % TU) * TV + (j + 1) % TV, k3 = i * TV + (j + 1) % TV;
            const int cross = (sxv[k1] - sxv[k]) * (syv[k3] - syv[k]) - (syv[k1] - syv[k]) * (sxv[k3] - sxv[k]);
            if (cross <= 0) continue;
            const int32_t zc = (tz[k] + tz[k2]) / 2;
            const int bucket = clampi(63 - (zc - 9000) / 160, 0, 63);   // far first
            next_quad[k] = bucket_head[bucket]; bucket_head[bucket] = (int16_t)k;
        }
    // light from upper left, toward the viewer
    const int32_t lx = -7000, ly = -9000, lz = -11000;
    for (int bkt = 0; bkt < 64; ++bkt)
        for (int k = bucket_head[bkt]; k >= 0; k = next_quad[k]) {
            const int i = k / TV, j = k % TV;
            const int k1 = ((i + 1) % TU) * TV + j, k2 = ((i + 1) % TU) * TV + (j + 1) % TV, k3 = i * TV + (j + 1) % TV;
            int32_t n0, n1, n2;
            rotate(nx[k], ny[k], nz[k], a, b, &n0, &n1, &n2);
            const int32_t d = (mul14(n0, lx) + mul14(n1, ly) + mul14(n2, lz)) >> 1;  // ~ -8192..8192
            const int shade = clampi((d + 8000) * 8 / 15000, 0, 7);
            const uint16_t *tex = torus_tex + shade * 32 * 16;
            const int quad[4] = {k, k1, k2, k3};
            static const int qu[4] = {0, 32, 32, 0}, qvv[4] = {0, 0, 16, 16};
            static const int idx[2][3] = {{0, 1, 2}, {0, 2, 3}};
            for (int f = 0; f < 2; ++f) {
                for (int c = 0; c < 3; ++c) {
                    const int m = idx[f][c];
                    const int vk = quad[m];
                    tri[c * 5 + 0] = sxv[vk] << 16; tri[c * 5 + 1] = syv[vk] << 16;
                    tri[c * 5 + 2] = qu[m] << 16; tri[c * 5 + 3] = qvv[m] << 16; tri[c * 5 + 4] = qv[vk];
                }
                const uint32_t args[5] = {A(tri), A(tex), 32, 16, 2};
                submit(CMD_TRI, args, 5);
            }
        }
    caption("TEXTURED POLYGONS", "400-triangle torus, perspective-correct", ms - 900, 6200);
}

// ------------------------------------------------------------------ scene: outro
static const char *const credits[] = {
    "A console from Player Two Start, an alternate",
    "history in which Nintendo and Sony never split.",
    "",
    "21.477 MHz accelerator, 2 MB RAM, a texture-",
    "mapping raster unit and CD-quality audio.",
    "",
    "Everything here was drawn by the emulated add-on.",
    "Code and music: Claude, December 2026.",
};
static void scene_outro(int ms) {
    const int fade = ms > 11000 ? (ms - 11000) * 256 / 900 : 0;
    space_background(ms < 400 ? 256 - ms * 256 / 400 : fade, 0);
    if (fade < 200) {
        disc(160, 30, 22, ms / 5, 120, 3 * 16384);
        const int lw = LOGO_W * 6 / 10, lh = LOGO_H * 6 / 10;
        blit(logo_tex, LOGO_W, LOGO_H, (W - lw) / 2, 54, lw, lh, 1, 0);
        int budget = (ms - 600) / 26;
        for (unsigned i = 0; i < sizeof credits / sizeof *credits && budget > 0; ++i) {
            text_center(credits[i], 104 + (int)i * 14, budget, 1);
            budget -= slen(credits[i]) + 6;
        }
    }
}

// ------------------------------------------------------------------ main
void pts_main(void) {
    { const uint32_t a[1] = {W}; submit(CMD_DISPLAY, a, 1); }
    { const uint32_t a[3] = {W, W, H}; submit(CMD_TARGET, a, 3); }
    { const uint32_t a[2] = {0, 0xffff}; submit(CMD_COMPOSE, a, 2); }   // hide the SNES layer
    torus_init();
    for (;;) {
        { const uint32_t a[3] = {2, 0, 0}; submit(CMD_CD_PLAY, a, 3); }
        last_flip = PTS_MMIO[PTS_FRAME];
        const uint32_t start_frame = last_flip;
        for (;;) {
            const uint32_t sample = PTS_MMIO[PTS_CD_SAMPLE];
            const uint32_t state = PTS_MMIO[PTS_CD_STATE];
            // Before the drive reaches the track, hold the title at time zero.
            int ms = (int)(sample * 10 / 441);
            if (!sample && (PTS_MMIO[PTS_FRAME] - start_frame) > 600) ms = (int)((PTS_MMIO[PTS_FRAME] - start_frame) * 50 / 3);
            if (state & 2) break;                                        // track ended: loop the demo
            if (ms < 8000) scene_title(ms);
            else if (ms < 24000) scene_flight(ms - 8000);
            else if (ms < 40000) scene_corridor(ms - 24000);
            else if (ms < 52000) scene_torus(ms - 40000);
            else if (ms < 64500) scene_outro(ms - 52000);
            else break;
            flip();
        }
    }
}

#include "pts_cd.h"

enum { BACKDROP = 0x100, HEARTBEAT = 8, PAD_START = 8, PAD_A = 256 };
static uint16_t fill_color;
static uint16_t texture[8 * 8];
static int32_t vertices[3][5];

static void draw_background(uint16_t color) {
    fill_color = color;
    const uint32_t blit[] = {(uint32_t)(uintptr_t)&fill_color, 1, 1, 0, 0, 256, 224, 0};
    pts_submit(PTS_BLIT, blit, sizeof blit / sizeof *blit);
}

static void triangle(unsigned x, unsigned y, uint32_t color, unsigned size) {
    const uint32_t args[] = {x, y - size, x - size, y + size, x + size, y + size, color};
    pts_submit(PTS_TRIANGLE, args, sizeof args / sizeof *args);
}

static void textured_plane(unsigned phase) {
    // A shallow trapezoid shows reciprocal-depth interpolation on a grid.
    const int32_t corners[4][5] = {
        {108 + (phase & 7), 152, 0, 0, 1},
        {149 + (phase & 7), 152, 8, 0, 1},
        {79, 198, 0, 8, 3},
        {177, 198, 8, 8, 3},
    };
    const unsigned indices[2][3] = {{0, 1, 2}, {1, 3, 2}};
    const uint32_t args[] = {
        (uint32_t)(uintptr_t)vertices, (uint32_t)(uintptr_t)texture, 8, 8, 2,
    };
    for (unsigned face = 0; face < 2; ++face) {
        for (unsigned point = 0; point < 3; ++point) {
            for (unsigned component = 0; component < 5; ++component) {
                vertices[point][component] = corners[indices[face][point]][component] * 65536;
            }
        }
        pts_submit(PTS_TEXTURED_TRIANGLE, args, sizeof args / sizeof *args);
    }
}

void pts_main(void) {
    unsigned previous = 0;
    unsigned playing = 0;
    const uint32_t background = pts_color(4, 4, 9);
    const uint32_t port_colors[] = {
        pts_color(30, 12, 14), pts_color(8, 26, 22),
        pts_color(29, 22, 10), pts_color(23, 13, 29),
    };
    const uint32_t count = PTS_MMIO[PTS_CD_AUDIO_TRACKS];
    unsigned track = 2;
    for (unsigned y = 0; y < 8; ++y) {
        for (unsigned x = 0; x < 8; ++x) {
            const unsigned line = (x & 3) == 0 || (y & 3) == 0;
            texture[y * 8 + x] = line ? pts_color(18, 28, 31)
                : (x ^ y) & 1 ? pts_color(6, 12, 16) : pts_color(13, 20, 22);
        }
    }

    for (;;) {
        unsigned pads[4];
        for (unsigned i = 0; i < 4; ++i) pads[i] = PTS_SHARED(uint16_t, i * 2);
        const unsigned pressed = pads[0] & ~previous;
        previous = pads[0];

        if (count && (pressed & PAD_A)) {
            track = track + 1 < count + 2 ? track + 1 : 2;
            playing = 0;
            pts_submit(PTS_CD_STOP, 0, 0);
        }
        if (count && (pressed & (PAD_START | PAD_A))) {
            playing ^= 1;
            if (playing) {
                const uint32_t args[] = {track, 0, 1};
                pts_submit(PTS_CD_PLAY, args, sizeof args / sizeof *args);
            } else {
                pts_submit(PTS_CD_STOP, 0, 0);
            }
        }

        const unsigned phase = PTS_SHARED(uint8_t, HEARTBEAT);
        PTS_SHARED(uint16_t, BACKDROP) = (uint16_t)pts_color((playing ? 18 : 6) + (phase >> 5), 9, 15);

        draw_background((uint16_t)background);
        for (unsigned i = 0; i < 4; ++i) {
            const unsigned x = 35 + i * 62;
            triangle(x, 116, pts_color(13, 13, 19), 26);
            triangle(x, 116, port_colors[i], pads[i] ? 24 : 13);
        }
        textured_plane(phase);
        const unsigned playhead = PTS_MMIO[PTS_CD_SAMPLE] >> 8;
        const unsigned track_length = PTS_MMIO[PTS_CD_TRACK_FRAMES] >> 8;
        const unsigned cursor = track_length ? 19 + playhead * 218 / track_length : 19;
        triangle(cursor, 211, pts_color(18, 29, 31), 5);
        PTS_MMIO[PTS_COMMAND] = PTS_FLIP;
        pts_wait_frame();
    }
}

#ifndef PTS_CD_H
#define PTS_CD_H

#include <stdint.h>

#define PTS_MMIO ((volatile uint32_t *)0x1f800000u)
#define PTS_SHARED(type, offset) (*(volatile type *)(0x80000000u + (offset)))

enum pts_register {
    PTS_COMMAND = 0,
    PTS_FRAME = 0,
    PTS_CD_BUSY = 1,
    PTS_CD_HEAD = 2,
    PTS_ARG = 4,
    PTS_CD_TRACK = 24,
    PTS_CD_SAMPLE = 25,
    PTS_CD_STATE = 26,
    PTS_CD_TRACK_FRAMES = 27,
    PTS_CD_AUDIO_TRACKS = 28,
    PTS_VOICE_STATE = 29,
    PTS_MAIL_FROM_HOST = 32,
    PTS_MAIL_TO_HOST = 33,
    PTS_EVENTS = 34,
    PTS_IRQ_MASK = 35,
    PTS_ACK_EVENTS = 36,
    PTS_SIGNAL_HOST = 37,
    PTS_DMA_REMAINING = 38,
    PTS_WAIT = 64,
};

enum pts_command {
    PTS_READ_SECTORS = 1,
    PTS_DMA = 2,
    PTS_BLIT = 3,
    PTS_FLIP = 4,
    PTS_SAMPLE_PLAY = 6,
    PTS_AUDIO_STOP_ALL = 7,
    PTS_TRIANGLE = 8,
    PTS_DMA_QUEUED = 9,
    PTS_TEXTURED_TRIANGLE = 10,
    PTS_CD_PLAY = 11,
    PTS_CD_STOP = 12,
    PTS_SAMPLE_MIX = 13,
    PTS_SAMPLE_STOP = 14,
    PTS_PPU_COMPOSE = 15,
    PTS_REQUEST_DISC = 16,
    PTS_INDEXED_FRAME = 17,
    PTS_INDEXED_BATCH = 18,
    PTS_RASTER_TARGET = 19,
    PTS_DISPLAY_MODE = 20,
};

static inline void pts_submit(enum pts_command command, const uint32_t *args, unsigned count) {
    for (unsigned i = 0; i < count; ++i) PTS_MMIO[PTS_ARG + i] = args[i];
    PTS_MMIO[PTS_COMMAND] = command;
}

static inline uint32_t pts_color(unsigned red, unsigned green, unsigned blue) {
    return (red & 31) | ((green & 31) << 5) | ((blue & 31) << 10);
}

static inline void pts_wait_frame(void) {
    PTS_MMIO[PTS_WAIT] = 0;
}

#endif

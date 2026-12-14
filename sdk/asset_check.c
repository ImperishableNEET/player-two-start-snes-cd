#include "pts_cd.h"

// The first 512 bytes stay visible while the SNES selects page 8.
enum {
    ASSET_REQUEST = 0x110,
    ASSET_DONE = 0x112,
    ASSET_PHASE = 0x113,
    ASSET_ACCEPTED = 0x114,
    ASSET_VISIBLE = 0x115,
    MUSIC_MODE = 0x116,
    ASSET_VARIANT = 0x117,
    ASSET_LATENCY = 0x118,
    ASSET_START_HEARTBEAT = 0x11a,
    SWAP_STATE = 0x11b,
    ASSET_ISSUED_FRAME = 0x11c,
    ASSET_DONE_FRAME = 0x120,
    ASSET_ERROR = 0x124,
    ASSET_STAGING = 0x18000,
    ASSET_PAGE = 0x10200,
    ASSET_BYTES = 42,
    ASSET_SECTORS = 4,
    PAD_SELECT = 4,
    PAD_START = 8,
    MAIL = 1,
    MEDIA_EVENT = 8,
    CONTINUATION = 96,
    REQUEST_MEDIA = 16,
    MEDIA_ID = 0x9c / 4,
    MEDIA_STATUS = 0xa4 / 4,
    CD_READ_RESULT = 0xb4 / 4,
};

enum asset_phase {ASSET_READY, ASSET_READING, ASSET_COPYING};
enum asset_result {DISC_OK = 1, BAD_RECORD = 0xfd, TIMED_OUT = 0xfe};

static uint16_t fill_color;
static int8_t chip_wave[128];
static uint16_t display_palette[4];

static void chip_prepare(void) {
    for (unsigned i = 0; i < 64; ++i) {
        const int position = (int)i;
        chip_wave[i] = (position < 32 ? position : 63 - position) * 7 - 108;
        chip_wave[64 + i] = position < 24 ? 82 : -82;
    }
    const uint32_t copy[] = {0, (uint32_t)(uintptr_t)chip_wave, 2, 0, sizeof chip_wave};
    pts_submit(PTS_DMA, copy, sizeof copy / sizeof *copy);
}

static void chip_voice(unsigned voice, unsigned waveform, unsigned rate, unsigned volume,
                       unsigned pan) {
    const uint32_t args[] = {voice, waveform * 64, 64, rate, volume, 1, pan};
    pts_submit(PTS_SAMPLE_PLAY, args, sizeof args / sizeof *args);
}

static void chip_stop(void) {
    for (unsigned voice = 0; voice < 3; ++voice) {
        const uint32_t args[] = {voice};
        pts_submit(PTS_SAMPLE_STOP, args, 1);
    }
}

static void chip_beat(unsigned beat) {
    // Pitch values are the sample rate for a 64-sample single-period loop.
    static const uint16_t lead[] = {16744, 21096, 25088, 21096, 18800, 16744, 14080, 12544};
    static const uint16_t bass[] = {4186, 3520, 3136, 3520};
    static const uint16_t upper[] = {8368, 10548, 9400, 7040};
    chip_voice(0, 0, bass[(beat >> 1) & 3], 73, 118);
    chip_voice(1, 1, lead[beat & 7], 25, 184);
    chip_voice(2, 0, upper[(beat >> 1) & 3], 38, 57);
}

static void select_music(unsigned mode) {
    if (mode) {
        chip_stop();
        const uint32_t track[] = {2, 0, 1};
        pts_submit(PTS_CD_PLAY, track, 3);
    } else {
        pts_submit(PTS_CD_STOP, 0, 0);
        chip_beat(0);
    }
    PTS_SHARED(uint8_t, MUSIC_MODE) = mode;
}

static void fill(unsigned x, unsigned y, unsigned w, unsigned h, uint16_t color) {
    fill_color = color;
    const uint32_t args[] = {(uint32_t)(uintptr_t)&fill_color, 1, 1, x, y, w, h, 0};
    pts_submit(PTS_BLIT, args, sizeof args / sizeof *args);
}

static void draw_control_panel(unsigned phase, unsigned frame, unsigned delay) {
    const uint16_t panel = pts_color(3, 4, 7);
    const uint16_t edge = pts_color(11, 14, 20);
    const uint16_t well = pts_color(6, 8, 13);
    const uint16_t accent = pts_color(12, 28, 30);
    const uint16_t amber = pts_color(31, 17, 4);
    const uint16_t green = pts_color(8, 27, 18);
    const uint16_t red = pts_color(31, 5, 5);
    const unsigned error = PTS_SHARED(uint8_t, ASSET_ERROR);
    const unsigned ready = PTS_SHARED(uint8_t, ASSET_VISIBLE) != 0xff;

    fill(0, 64, 256, 160, panel);
    fill(16, 88, 224, 2, edge);
    for (unsigned i = 0; i < 3; ++i) {
        const uint16_t signal = phase == i ? (i ? amber : error ? red : green) : edge;
        fill(17 + i * 75, 98, 72, 11, well);
        fill(19 + i * 75, 100, 68, 7, signal);
    }

    fill(17, 133, 222, 15, well);
    unsigned length = phase && delay ? delay * 12u : ready ? 218 : 1;
    if (length > 218) length = 218;
    fill(19, 135, length, 11, phase ? amber : error ? red : green);

    for (unsigned i = 0; i < 4; ++i) {
        const unsigned x = 17 + i * 57;
        const unsigned colored = ready && PTS_SHARED(uint8_t, ASSET_VISIBLE) < 3;
        fill(x, 157, 51, 30, edge);
        fill(x + 2, 159, 47, 26, colored ? display_palette[i] : well);
    }

    fill(17, 207, 222, 2, edge);
    if (PTS_SHARED(uint8_t, SWAP_STATE) == 1) {
        fill(17 + (frame & 63) * 3, 201, 16, 3, amber);
    } else {
        fill(17 + (frame & 63) * 3, 201, 16, 3, accent);
    }
    PTS_MMIO[PTS_COMMAND] = PTS_FLIP;
}

static void send_result(uint32_t mail, unsigned frame, unsigned issued, unsigned error) {
    PTS_SHARED(uint8_t, ASSET_ERROR) = error;
    PTS_SHARED(uint8_t, ASSET_DONE) = mail & 255;
    PTS_SHARED(uint16_t, ASSET_LATENCY) = frame - issued;
    PTS_SHARED(uint32_t, ASSET_DONE_FRAME) = frame;
    PTS_MMIO[PTS_MAIL_TO_HOST] = mail;
    PTS_MMIO[PTS_SIGNAL_HOST] = 1;
}

void pts_main(void) {
    static const unsigned lbas[] = {32, 40, 36};
    uint32_t active_mail = 0;
    unsigned draw_frame = 0;
    unsigned issued = 0;
    unsigned previous = 0;
    unsigned music = 0;
    unsigned continue_disc = 0;
    unsigned deferred_swap = 0;
    unsigned last_accepted = 0;
    enum asset_phase phase = ASSET_READY;

    chip_prepare();
    chip_beat(0);
    for (;;) {
        const unsigned frame = PTS_MMIO[PTS_FRAME];
        const unsigned pad = PTS_SHARED(uint16_t, 0);
        const unsigned pressed = pad & ~previous;
        previous = pad;

        const unsigned accepted = PTS_SHARED(uint8_t, ASSET_ACCEPTED);
        if (accepted != last_accepted && !PTS_SHARED(uint8_t, ASSET_ERROR)) {
            for (unsigned i = 0; i < 4; ++i) {
                display_palette[i] = PTS_SHARED(uint16_t, ASSET_PAGE + 32 + 2 * i);
            }
        }
        last_accepted = accepted;

        if ((pressed & PAD_START) && PTS_SHARED(uint8_t, SWAP_STATE) != 1) {
            if (PTS_MMIO[PTS_CD_AUDIO_TRACKS]) {
                music ^= 1;
                select_music(music);
            }
        }
        if (!music && frame % 12 == 0) chip_beat(frame / 12);
        if ((pressed & PAD_SELECT) && !continue_disc) deferred_swap = 1;

        const unsigned events = PTS_MMIO[PTS_EVENTS];
        if (phase == ASSET_READY) {
            if (PTS_SHARED(uint8_t, SWAP_STATE) == 1) {
                if (PTS_MMIO[MEDIA_ID] == CONTINUATION && PTS_MMIO[MEDIA_STATUS] == 0) {
                    PTS_MMIO[PTS_ACK_EVENTS] = MEDIA_EVENT;
                    PTS_SHARED(uint8_t, SWAP_STATE) = 2;
                    continue_disc = 1;
                    if (music && PTS_MMIO[PTS_CD_AUDIO_TRACKS]) select_music(1);
                }
            } else if (events & MAIL) {
                const uint32_t request = PTS_MMIO[PTS_MAIL_FROM_HOST];
                const unsigned asset = (request >> 8) & 255;
                PTS_MMIO[PTS_ACK_EVENTS] = MAIL;
                if (asset < 3) {
                    const uint32_t args[] = {lbas[asset], ASSET_SECTORS, ASSET_STAGING};
                    active_mail = request;
                    issued = frame;
                    PTS_SHARED(uint8_t, ASSET_ERROR) = 0;
                    PTS_SHARED(uint32_t, ASSET_ISSUED_FRAME) = frame;
                    PTS_SHARED(uint8_t, ASSET_START_HEARTBEAT) = PTS_SHARED(uint8_t, 8);
                    pts_submit(PTS_READ_SECTORS, args, 3);
                    phase = ASSET_READING;
                }
            } else if (deferred_swap &&
                       PTS_SHARED(uint8_t, ASSET_ACCEPTED) == PTS_SHARED(uint8_t, ASSET_REQUEST)) {
                const uint32_t args[] = {CONTINUATION};
                PTS_MMIO[PTS_ACK_EVENTS] = MEDIA_EVENT;
                pts_submit((enum pts_command)REQUEST_MEDIA, args, 1);
                deferred_swap = 0;
                PTS_SHARED(uint8_t, SWAP_STATE) = 1;
            }
        } else if (frame - issued >= 120) {
            send_result(active_mail, frame, issued, TIMED_OUT);
            phase = ASSET_READY;
        } else if (phase == ASSET_READING && !PTS_MMIO[PTS_CD_BUSY]) {
            const unsigned result = PTS_MMIO[CD_READ_RESULT];
            if (result != DISC_OK || PTS_SHARED(uint8_t, ASSET_STAGING + 40) != (active_mail >> 8 & 255)) {
                send_result(active_mail, frame, issued, result && result != DISC_OK ? result : BAD_RECORD);
                phase = ASSET_READY;
            } else {
                const uint32_t args[] = {0, ASSET_STAGING, 0, ASSET_PAGE, ASSET_BYTES};
                pts_submit(PTS_DMA_QUEUED, args, 5);
                phase = ASSET_COPYING;
            }
        } else if (phase == ASSET_COPYING && !PTS_MMIO[PTS_DMA_REMAINING]) {
            send_result(active_mail, frame, issued, 0);
            PTS_MMIO[PTS_ACK_EVENTS] = 2 | 4;
            phase = ASSET_READY;
        }

        PTS_SHARED(uint8_t, ASSET_PHASE) = phase;
        draw_control_panel(phase, draw_frame++, frame - issued);
        pts_wait_frame();
    }
}

# SNES-CD Rev 4 hardware contract

## Status and rules

This is contract version 1 for the *Player Two Start* SNES-CD. It freezes the machine as shipped in the developer kit of December 13, 2026, the build that added `sample-voice.js`, and adds three changes. Everything in this doc and in the kit's PTS2.md, HANDS.md, REV3.md, DRIVE.md and REV4.md is the contract. Where those docs and this one disagree, this one wins. The tests in Conformance tests are its executable form: a build conforms when all of them pass.

**The three changes in version 1**

| Change | What it fixes | Mechanism | Compatibility |
| --- | --- | --- | --- |
| A. Protected vector page | The SNES can overwrite the R3000 exception vector stub at $0080 through the shared window | Accelerator RAM $0080–$00FF is read-only from the SNES on every path | No shipped supervisor writes there |
| B. General indexed raster | Command 18 hardcodes Doom's 320-byte rows, 128-texel columns and 64 × 64 flats | New command 19 sets the target; mode bits set texture sizes | Mode words 0 and 1 with no command 19 behave exactly as Rev 4 |
| C. Native 320-wide display | The expansion plane is fixed at 256 × 224, so 320-wide sources lose columns | New command 20 selects 256 or 320 columns | Default stays 256 |

**Rules**

- **Existing discs keep working unchanged.** Every PTS1, Rev 2, Rev 3 and Rev 4 disc must boot and behave as before. The legacy defaults in B and C exist for this.
- **Hardware is frozen for software work.** Astra and any other agent writing games work against this contract and don't change device behaviour, costs or memory sizes.
- **Changing the contract** takes three things: a written proposal, a new or changed conformance test, and your sign-off. The proposal must cite either the source dossier or a cycle profile showing the bottleneck. Then the version number goes up.
- **Memory timing is ideal by design.** The R3000 executes one instruction per cycle from zero-wait-state memory, with no cache misses. Only multiply, divide and the documented device charges cost extra. This is a fiction-first choice: Player Two Start has Doom running "exceptionally well" on the 21 MHz processor, and a realistic 1992 memory system would undercut that. Results under this contract describe the SNES-CD as the story tells it, not what a real 1992 R3000 add-on could have done. Adding wait states, a cache model or memory stalls is a contract change.
- **Still open by design:** physical bus contention, cartridge-side IRQ under Snes9x, and anything the existing docs call an estimate. They stay emulator policy, not contract.

## Machine overview and memory maps

Two processors share one cartridge. A standard SNES (65C816, PPU and SPC700, emulated by Snes9x) runs a LoROM supervisor. Its 8 KiB of declared SRAM is the H.A.N.D.S. window. The add-on's R3000-compatible accelerator runs MIPS I code at **21,477,000 Hz**. Time is divided into 60 Hz display ticks of **357,950 cycles**. CPU instructions and device commands draw on that one budget. Work past the end of a tick carries into the next one.

**R3000 address map**

| Address | Contents |
| --- | --- |
| $00000000–$001FFFFF | 2 MiB accelerator RAM, also seen at $80000000 and $A0000000 |
| $00000000–$00001FFF | Exchange window shared with the SNES (see H.A.N.D.S.) |
| $00000080–$000000FF | Exception vector stub. Protected from the SNES by change A |
| $00002000 onward | Resident boot image, up to 512 KiB, then data and BSS |
| $08000000 onward | ROM aperture for non-resident discs; disabled by resident boot |
| $1F800000–$1F8000B8 | Device registers: the PTS1 word offsets from $FFFF0000, moved here |
| $1F800100 | Write any word: yield to the next tick |
| $1F800104 | Write any word: halt the accelerator |
| $1F800108 | Write a cause code: fault the accelerator |

**Device register words** (offsets from $1F800000)

| Offset | Read | Write |
| --- | --- | --- |
| $00 | Frame number | Command number (issues the command) |
| $04, $08 | CD busy, next data LBA | — |
| $10–$2C | — | Command arguments, in order |
| $60–$74 | CD-DA track, sample cursor, flags, track length, track count, active voice mask | — |
| $80–$98 | H.A.N.D.S. mailbox, events, mask, queued DMA bytes left | Mailbox, mask, acknowledge, signal host |
| $9C–$B8 | Drive status (see Disc, drive and CD audio) | — |

**Device memory banks**, for DMA commands 2 and 9

| Bank | Size | Purpose |
| --- | --- | --- |
| 0 | 2 MiB | Shared accelerator RAM |
| 1 | 512 KiB | Video: two expansion-plane pages |
| 2 | 256 KiB | Sample RAM, signed 8-bit PCM |
| 3 | 32 KiB | Save RAM, persisted per disc identity |
| 4 | 64 KiB | Tile RAM, for PTS1 discs |

**Video.** The expansion plane is two RGB555 pages that flip with command 4. It is 256 × 224 by default, and 320 × 224 under change C. Page *n* starts at video word *n* × width × 224. Command 15 overlays the SNES picture on the top *N* lines, either opaque or colour-keyed. Only the SNES can write SNES PPU memory.

**SNES side.** The supervisor sees four controller ports through the multitap, plus the 8 KiB window at $70:0000–$70:1FFF. Under Snes9x the window is latched once per SNES frame. There is no cartridge IRQ line to the SNES.

## H.A.N.D.S. window and mailbox

The SNES reaches accelerator RAM only through the 8 KiB SRAM window at $70:0000. The emulator copies the window in before each SNES frame and copies it back afterwards. Writes made during a frame land when that frame ends.

**Rev 3 banked layout** (discs with the shared-drive flag)

| SNES offset | Contents |
| --- | --- |
| $0000–$01FF | Always the first 512 bytes of accelerator RAM (the control area) |
| $0200–$1FFF | The same offsets within the 8 KiB page selected at $01F0 |
| $01E0–$01E3 | Reply payload from the R3000, little-endian |
| $01E4–$01E7 | Request payload for the R3000 |
| $01E8 | Pending events from H.A.N.D.S.: bit 0 mail, 1 CD read done, 2 queued DMA done, 3 media change |
| $01E9 | Write bits to acknowledge events |
| $01EA | Host event mask |
| $01EB | Write bit 0 to signal the R3000 |
| $01F0 | Page requested, 0–255; takes effect next frame |
| $01F1 | Page exposed during this frame |

Rev 2 discs see all 8 KiB of page 0 instead, with no mailbox fields. PTS1 discs reach the same registers through the direct cartridge bus at $5FF0–$5FFC and the window at $6000–$7FFF. The R3000 side uses the registers at $80–$98 and can take events on interrupt line IP2. The SNES polls; there is no cartridge IRQ to it under Snes9x.

**Offsets the shipped supervisors use:** pads at $0000–$0007, a heartbeat at $0008, the backdrop colour at $0100, and the asset protocol at $0110–$0124. None falls in the protected range.

### Change A: protected vector page

The R3000's normal exception vector, $80000080, is physical RAM $0080. The SDK's `crt0.S` copies a stub of at most 128 bytes there. Before this change, the SNES could overwrite that stub in any frame, and the next exception or interrupt would jump into whatever it wrote.

- **Accelerator RAM $0080–$00FF is read-only from the SNES.** The SNES still reads the accelerator's current bytes there. SNES writes to those offsets are discarded at frame end.
- **It applies on every path:** the Rev 3 banked window, the Rev 2 unbanked window, and the direct cartridge bus while page 0 is selected. Other pages are unaffected.
- **The R3000 can still write the range**, which is how `crt0.S` installs the stub.
- **Test:** three checks write $AA across the range from the SNES side and require the accelerator's bytes to be unchanged. A stub whose bytes can't change stays callable, which covers REV4.md's "handler callable" requirement without needing a full exception round trip.

## Disc, drive and CD audio

Nothing in this section changes in version 1. DRIVE.md and the drive tests remain the detailed reference.

**Disc header** (sector 0, 2,048 bytes, little-endian)

| Byte | Field |
| --- | --- |
| 0 | Tag: `PTS1` or `PTS2` |
| 4 | Accelerator program length |
| 8 | Supervisor ROM length |
| 12 | Data track sector count, including the header |
| 16 | Total stereo PCM frames |
| 20 | Media ID (nonzero on Rev 3) |
| 24 | CD audio track count (PTS2) |
| 28 | Drive revision: 1 = shared-head Rev 3 drive and banked window |
| 32–79 | Title, UTF-8, zero-padded |
| 80–475 | Up to 99 track lengths in stereo frames |
| 476 | Disc set ID (nonzero on Rev 3) |
| 480 | 1 = resident boot (executable loads from LBA 1 into RAM at $2000) |
| 484 | 1 = buffered CD audio |
| 488 | Dedicated title-music track number, or 0 |

Track 1 is data in 2,048-byte sectors. CD audio tracks follow as 44.1 kHz signed 16-bit stereo, at 588 stereo frames per simulated sector.

**Drive timing** (Rev 3 drive)

- **One head** serves either data or CD audio at a time. A data read pauses CD audio at its exact sample, then seeks back and resumes there.
- **Seeks:** a nonsequential seek takes 6 frames plus 1 frame per 450 sectors, capped at 30. A sequential read starts at once.
- **Transfer:** bursts alternate 2 and 3 sectors per frame, which is 300 KiB/s.
- **Discs:** spin-up after insertion takes 30 frames. Command 16 requests a disc by media ID.
- **Status registers** $9C–$B8: mounted and expected media ID, drive state, head LBA, delay remaining, media generation, read result, and the frames for which data held the CD-audio track.
- **Buffered CD audio** (header byte 484) is the mode `test-drive.cjs` checks. Repeated seeks don't break playback, loops wrap without restarting, and data reads have a bounded wait.

**Audio**

- **CD audio:** command 11 plays a track from a sample offset, with optional looping. Command 12 stops it. Playback advances 735 stereo frames per tick.
- **Sample voices:** 16 voices of signed 8-bit PCM from sample RAM, at 1,000–48,000 Hz, with volume and pan of 0–255 each. Command 6 starts a voice, 13 changes its mix, 14 stops it, and 7 stops everything.
- **Browser resampling** of low-rate voices (`sample-voice.js`) is presentation only and outside the contract.

## Device commands and costs

Write the arguments to the argument registers in order, then the command number to offset $00. A bad range or unknown command faults the guest. Costs are charged in accelerator cycles against the 357,950-cycle tick.

| # | Command | Arguments | Cost |
| --- | --- | --- | --- |
| 1 | Read sectors | LBA, sector count, RAM destination; one read outstanding | Drive timing |
| 2 | DMA | Source bank, offset, destination bank, offset, byte count | 1 per byte |
| 3 | Blit | RAM offset, source width, height, x, y, destination width, height, flags, angle | 2 per destination pixel |
| 4 | Flip | — | 0 |
| 5 | Start CD track 2 (PTS1 form) | Loop flag | 0 |
| 6 | Start voice | Slot, sample offset, bytes, rate, volume, loop, pan | 0 |
| 7 | Stop all audio | — | 0 |
| 8 | Flat triangle | Three x,y pairs, RGB555 colour | 2 per clipped bounding-box pixel |
| 9 | Queued DMA | As command 2; up to 16,384 bytes at each tick start, after CD sectors | 1 per byte |
| 10 | Textured triangle | Descriptor offset, texture offset, width, height, flags | 4 per pixel affine, 6 perspective |
| 11 | Play CD track | Track (from 2), sample offset, loop flag | 0 |
| 12 | Stop CD audio | — | 0 |
| 13 | Mix voice | Voice, gain, pan | 0 |
| 14 | Stop voice | Voice | 0 |
| 15 | SNES overlay | Lines from the top (0–224), colour key or $FFFF for opaque | 0 |
| 16 | Request disc | Media ID | 0 |
| 17 | Indexed frame | Source, palette (256 RGB triples), width, height | 2 × display width × 224 + 768 |
| 18 | Indexed raster batch | Descriptor list, count (1–128) | 12 per descriptor + 4 per pixel |
| 19 | Raster target (new, change B) | Row stride, width, height | 0 |
| 20 | Display mode (new, change C) | Width: 256 or 320 | 0 |

The SDK header `pts_cd.h` names commands 1–15 only. It should add 16–20.

### Change B: general indexed raster

Command 18 draws columns and spans from 8-bit textures through a 256-entry lookup table into an 8-bit buffer in RAM. Doom's sizes stop being built in; they become the defaults.

- **Command 19** sets the target buffer's row stride (1–4,096 bytes), width (1–640) and height (1–480). Stride must be at least the width. **Defaults at reset: 320, 320, 200.** Anything else faults with "Invalid raster target".
- **Descriptors** keep their nine words: mode, destination, texture, lookup table, pixel count, U, V, dU, dV, with 16.16 texture coordinates.
- **Mode word layout:**
  - Bits 0–7: kind. 0 is a column, 1 is a span.
  - Bits 8–11: log2 of U size, 1–10. For a column this is the texture length; for a span, the texture width. 0 means the legacy size: 128 for columns, 64 for spans.
  - Bits 12–15: log2 of V size for spans, 1–10. 0 means 64. Must be 0 for columns.
  - Bits 16–31: reserved, must be 0.
- **Columns** step by the target stride and may be at most the target height. **Spans** step one byte and may be at most the target width.
- **Texel address:** a column reads (U mod 2^u). A span reads (V mod 2^v) × 2^u + (U mod 2^u). Texture range is checked against 2^(u+v) bytes.
- **The whole batch is validated before anything is drawn.** A bad descriptor faults with "Indexed raster operand range", which the existing Rev 4 test expects.
- **Cost is unchanged.** Mode words 0 and 1 with no command 19 produce the same bytes and cycles as Rev 4.

### Change C: native 320-wide display

- **Command 20** selects 256 or 320 columns. Height stays 224. **Default at reset: 256.** Other widths fault. Changing width clears both pages; choosing the current width does nothing.
- **`deck.width`** reports the current width, and `scan(out)` fills width × 224 pixels. Hosts size their canvas from `deck.width`.
- **Commands 3, 8, 10 and 17** and the page layout use the current width for clipping and addressing.
- **Command 17** scales source columns to the display width and rows to 224 lines, by nearest pixel. A 320-wide source in 320 mode maps column for column.
- **SNES overlay:** the SNES picture stays 256 wide, and in 320 mode output column *x* shows SNES column ⌊x × 256 ÷ 320⌋.
- **Cost:** command 17's charge rises from 115,456 to 144,128 cycles at 320 wide. For Doom that's about 8% of a tick per picture, the honest price of native width.

## Conformance tests

`test-contract.cjs` is the executable contract. Run it with Node from anywhere, passing the kit folder:

```
node test-contract.cjs "path/to/SNES-CD Developer Kit"
```

It prints one line per check and exits nonzero if any check fails. It needs nothing beyond what the kit's own tests need: Node and the Relay Service discs in `doom-check/rev4`.

**What it checks**

| Group | Checks | Purpose |
| --- | --- | --- |
| FROZEN | The kit's eight suites: `test.cjs`, devices, R3000, CD audio, banked host, drive, Rev 4, Relay replay | Nothing that works today may break |
| FROZEN | Command 18 legacy column and span; command 17 at 256 wide, with exact bytes and cycle charges | Pins the Rev 4 behaviour changes B and C must preserve |
| CHANGE A | Banked window, unbanked window and direct bus each discard SNES writes to $0080–$00FF | Change A |
| CHANGE B | Command 19 stride; column and span texture sizes from mode bits; faults for reserved bits, bad sizes, over-long runs and bad targets; unchanged cost | Change B |
| CHANGE C | Command 20 and `deck.width`; command 17 at 320 wide; a triangle past x = 256; the SNES overlay mapping in `scan` | Change C |

**Results tonight**

- **The shipped kit:** 11 of 22 pass. All 11 frozen checks pass. All 11 change checks fail for the expected reason: no vector protection, "Unknown command 19", "Unknown command 20" and so on.
- **With the reference patch:** 22 of 22 pass, on a fresh copy of the kit. The patch touches only `machine.js` and `pts2-host.js` and applies cleanly with `patch -p1 --binary`. It exists to prove the tests can be satisfied, and it found one bug in them before you saw them.

**Not covered by these tests**

- **The browser hosts:** SNES-CD.html, the Doom players and the library page still draw a fixed 256 × 224 canvas. Under change C they must read `deck.width`, which needs a browser check.
- **`pts_cd.h`:** adding the constants for commands 16–20.
- **A cold-boot regression run** of every shipped disc after the patch, beyond what the existing suites cover.

## Astra's assignment: Doom on the frozen machine

**Step 1: make the contract green.** Apply the reference patch or write an equivalent implementation. Update the browser hosts to read `deck.width`, and add the missing constants to `pts_cd.h`. Then run `test-contract.cjs` and the kit's browser tests. This is the only hardware work in the assignment.

**Step 2: make Doom meet the bar without touching the hardware.** The fiction's standard is a port that "runs exceptionally well on the SNES-CD's 21 Mhz processor", keeps "all the texture details" and makes "invisible compromises" (source dossier E10; *Player Two Start*, Doom: The Basics).

**Baseline routes**, relayed from the December 13 run on the current discs. I haven't re-measured these.

| Disc and map | Modeled level boot | Average FPS, two routes | Worst picture gap |
| --- | --- | --- | --- |
| The Ultimate Doom, E1M1 Hangar | 20.1 s | 14.5–17.1 | 0.32 s |
| SIGIL, E3M1 Baphomet's Demesne | 26.5 s | 10.9–17.1 | 0.88 s |

These are two separate jobs:

- **Boot and stalls, with SIGIL as the test case.** SIGIL's worst gap contained three disc reads. Pre-baked per-map packs, read sequentially and kept resident, should cut both boot time and gameplay reads.
- **Frame rate, with Hangar as the test case.** Hangar's opening made no gameplay disc reads and still averaged 14.5 FPS, so it is bound by CPU and rendering. Profile first, per REV4.md's method, then change the engine.

**Proposed performance bar** (my proposal; it needs your sign-off before it binds Astra)

- At least 20 FPS average on every route. That's what the accelerator already reached on Relay Service.
- No picture gap over 0.25 seconds.
- Modeled level boot of 10 seconds or less, from disc insertion to the first gameplay picture, counted in emulated ticks. Fast Boot only shortens the wall-clock wait, so it doesn't change this figure.
- No CD audio underruns.
- A game-state hash on each route that matches the unaccelerated software build.
- Every texture kept.

**Allowed and not allowed**

- **Allowed:** any software change, including engine rewrites, pre-baked packs, lower-cost lighting, using the 320-wide mode and the raster target, and dropping deathmatch, which the fiction's port also lacks.
- **Not allowed:** changing device behaviour, cycle costs or memory sizes. Visible compromises also count against the bar: letterboxing, reduced view size and missing textures.
- **Hardware requests:** if profiling shows a device-level bottleneck, file a change proposal under Status and rules instead of working around it. Command 17's 115,456-cycle upload, about 13% of Relay's accelerated picture cost, is the likeliest candidate.

**Deliverables:** updated discs; profile JSON and replay hashes for each route; and a one-page report of the results against each line of the bar.

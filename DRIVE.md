# Rev 3 disc drive

Rev 3 PTS2 images opt in by setting the little-endian word at byte 28 to 1. Older PTS2 images use zero, and PTS1 images retain the original drive. A Rev 3 disc has a nonzero media ID at byte 20 and a nonzero set ID at byte 476. Discs in the same set share the set ID and have distinct media IDs. A continuation disc may set both executable lengths to zero and mount during a running session. Cold boot requires both executables.

The 2048-byte data track sectors are numbered from LBA zero. The first audio track starts at the data track sector count. Each later track starts after rounding the previous track up to 588 stereo sample frames per sector. Audio bytes remain tightly packed in the image. This layout derives simulated sector addresses from the header and does not require padding the raw PCM tracks.

## Timing

The drive services either a data request or CD-DA at a given time. A nonsequential seek takes six frames plus one frame per 450 sectors, capped at 30 frames. A sequential seek has no delay. A data burst transfers alternating two and three sectors per frame. The burst counts against the shared DMA budget. Audio advances by 735 stereo sample frames per 60 Hz tick, and the head follows its position.

A valid data request pauses CD-DA and freezes its exact sample cursor. When the read completes, the drive seeks back to the audio sector and resumes at that cursor. A loop that jumps to an earlier audio sector also seeks. Samples triggered by the separate PCM mixer keep running throughout. The browser receives a stop callback on hold and a start callback with the current sample cursor on resume.

## Changing discs

Command 16 takes the expected media ID at the first argument register. It opens the tray, cancels any outstanding sector read and latches the requested ID. Already transferred data remains in RAM. A guest can poll the drive state and request registers while its code continues to run.

`deck.swapDisc(bytes)` validates the disc header, media and set IDs, and audio directory before changing any state. The method can replace media directly when the guest has not requested a specific ID. A successful insertion spins up for 30 frames and then clears the request latch. H.A.N.D.S. event bit 3 signals both tray opening and the end of spin-up. Event bit 1 also signals cancellation of a pending sector read.

The running CPU, supervisor, cartridge RAM, graphics, sample voices and in-progress cartridge DMA persist across swaps. Save RAM keeps the identity of the originally booted disc. Swapping stops the old disc's CD audio. A new audio track needs a new play command.

## Status registers

These read-only accelerator registers use the same word offsets in both the physical R3000 map and the mirrored emulator map.

| Offset | Value |
|---|---|
| $9C | Mounted media ID, or 0 if the tray is open |
| $A0 | Expected media ID, or 0 if no disc is requested |
| $A4 | Drive state. 0 idle, 1 tray open, 2 spinning up, 3 seeking data, 4 reading data, 5 seeking audio, 6 playing audio |
| $A8 | Mechanical head LBA |
| $AC | Frames remaining in the current seek or spin-up delay |
| $B0 | Media generation. Starts at 1 and increments when media leaves or enters the drive |
| $B4 | Data request result. 0 pending or none, 1 complete, 2 cancelled, 3 media unavailable, 4 invalid range, 5 busy |
| $B8 | Session count of frames in which a data request held an active CD-DA track |

Audio flags at $68 include bit 3 for a held or seeking track and bit 4 for audible playback. The lower bits retain their Rev 2 meaning. The transport timers and head positions are part of this emulator's reconstructed hardware model.

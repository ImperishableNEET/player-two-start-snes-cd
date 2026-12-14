# Programming the SNES-CD

## Build a disc

Start with [sdk/diagnostic.c](sdk/diagnostic.c) and [sdk/pts_cd.h](sdk/pts_cd.h). The bundled diagnostic exercises the SNES display and controller path, C code on the R3000, perspective texturing and the CD audio transport. Zig 0.13.0 builds freestanding, little-endian MIPS I with o32 and soft float.

```powershell
python build_r3000.py sdk/diagnostic.c demo.n32 --zig zig
python -c "from pathlib import Path; from bridge_rom import supervisor_rom; Path('supervisor.sfc').write_bytes(supervisor_rom())"
python sdk.py pack demo.n32 supervisor.sfc demo.ptscd --title "Demo" --id 123 --pts2
```

In the emulator, choose **Open disc…** and select the resulting image. Supply `--track track02.pcm --track track03.pcm` to append two stereo 44.1 kHz signed little-endian 16-bit tracks. Use a distinct disc ID for each save namespace. Use `--data assets.bin --data-lba 64` to put assets at a known logical sector. The packer rejects an address inside the boot payload. Without a fixed sector it places the data after both programs. The repository's standalone build, `python build.py`, embeds a precompiled diagnostic and needs no Zig installation.

`pts_main` is the C entry point. The SDK handles memory initialization and supplies a small freestanding runtime. The [linker script](sdk/r3000.ld) specifies the RAM and ROM assignments. Keep the first 8 KiB of RAM for the supervisor window. Use unsigned fixed-point types or explicit signed math as appropriate. Source files can share one translation unit through includes with the default builder. The underlying core handles MIPS I load and branch delay slots. It uses the N32's timing model with the SNES-CD's 21.477 MHz clock. There is no modeled external cache or memory wait-state profile for the fictional device.

The monitor displays the R3000's byte PC and registers. Break at a hexadecimal byte address, step one CPU instruction, then resume. Single CPU steps leave the video and CD frame clock stopped. Step Frame advances the devices once. If the PC is still on a breakpoint, clear the address or step an instruction before resuming.

## Two processors

PTS2 runs a standard 65C816 LoROM program on the Snes9x CPU, PPU and APU. The ROM must declare 8 KiB of SRAM. The host sees that window at $70:0000–1FFF. Before each guest SNES frame, the emulator copies in the corresponding accelerator RAM. After the SNES frame, it copies the bytes back and runs the accelerator. The included supervisor places P1–P4 pad words at offsets 0, 2, 4 and 6, increments an 8-bit heartbeat at offset 8, and reads the low five bits of $100 for the backdrop red channel. These offsets belong to the sample ROM. Other programs can define their own protocol in the window.

The R3000 sees 2 MiB of RAM and the N32C image mapped at $08000000. The device registers documented under $FFFF0000 map to $1F800000 on this core. The H.A.N.D.S. device can signal the R3000 on COP0 IP2. PTS2 exposes the SRAM window on the SNES side through the unmodified Snes9x core. SNES-side $5FFx traps and cycle-level timing across the two processors are outside that adapter. The [device reference](HANDS.md) documents those registers and the existing PTS1 path.

Only the SNES can put tiles or sprites in its PPU memory under PTS2. Command 15 controls the display mix. The first argument is the number of native output lines, starting at the top, on which to composite the SNES output over the expansion plane. The next is a 15-bit RGB555 transparency key or $FFFF for opaque mixing. The default is 64 lines, opaque. Use 224 and a deliberately chosen key color to overlay sprites and background elements across the display. Color-key compositing uses the rendered SNES framebuffer. The expansion plane remains 256 × 224. Blitter flags 4 and 8 together rotate and expand bounds around the destination center.

## CD audio and samples

The PTS2 header uses the PTS1 layout with tag PTS2 and an added u32 music track count at byte 24. The header stores the PCM lengths in stereo frames as consecutive u32 values from byte 80. Track 1 is data. Track 2 starts at the end of the data sectors, followed immediately by succeeding tracks. The total PCM length in the header must equal the sum.

| Command | Arguments |
|---|---|
| 11 | Track number starting at 2, PCM frame offset, loop flag. Playback begins at the command's guest frame. Looping repeats from the chosen offset. |
| 12 | Stop CD audio. |
| 13 | Voice index, gain 0–255, pan 0–255. Update a running voice without retriggering. |
| 14 | Voice index. Stop that voice. |

The read-only registers at offsets $60–$74 report the selected track, current PCM sample frame, flags, selected track length, music track count, and a 16-bit mask of active sample voices. Flag bits 0–2 mean selected, ended and looping. Each completed guest frame advances the CD playhead by 735 stereo frames. The browser follows that clock on first audio unlock by starting at the current offset. Audio device output has the browser's scheduling latency. The emulated position remains available before the browser enables sound.

This is a private build using the bundled Snes9x core. The Snes9x license and binary provenance are under [snes-vendor](snes-vendor/README.md). The reused accelerator core has its own [MIT notice](LICENSE-N32).

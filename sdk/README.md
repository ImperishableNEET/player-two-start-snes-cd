# PTS2 C development

The SNES CD accelerator runs little-endian MIPS I code on the R3000 interpreter from Field Station 32. Use the included startup assembly, linker script and MMIO definitions to build a program with `void pts_main(void)` as its entry point. The program can include `pts_cd.h` without managing its own stack or copying initialized data.

Run these commands from the project root with Zig 0.13.0 on PATH. The optional `--zig` argument accepts an explicit path to that executable.

```powershell
python build_r3000.py sdk/diagnostic.c sdk/diagnostic.n32
python build.py
node test-r3000.cjs
```

The compiler emits a freestanding little-endian MIPS I o32 executable with software floating-point ABI conventions. The packer checks the linked instruction words and converts load segments to an N32C program image. The bundled runtime provides the basic C memory routines. Prefer integer and fixed-point arithmetic for software targeting this hardware. The default exception handler stops the program and reports the CP0 cause register. Supply an assembly symbol named `n32_exception` if you need an interrupt handler or exception recovery.

For a separate disc, compile your program, generate a supervisor cartridge and pack them together. The sample supervisor runs on the SNES core and exposes pad words and a heartbeat through the first 8 KiB of shared memory.

```powershell
python build_r3000.py my_program.c my_program.n32
python -c "from bridge_rom import supervisor_rom; from pathlib import Path; Path('bridge.sfc').write_bytes(supervisor_rom())"
python sdk.py pack my_program.n32 bridge.sfc my_disc.ptscd --pts2 --id 0x4001 --title "My Game"
```

Optional `--data` appends sector-aligned data and may be used with `--data-lba` to make its start sector predictable. Repeat `--track` to append CD audio tracks. Each file must contain raw little-endian 44.1 kHz signed 16-bit interleaved stereo frames without a WAV header. The first audio track is 2. Choose a fresh disc ID for an independent save slot. Load the output through the emulator's disc tray.

| Address | Purpose |
| --- | --- |
| $08000000 onward | Read-only program. Header declares the entry point. |
| $00000000–$001FFFFF | 2 MiB accelerator RAM. $80000000 and $A0000000 regions alias physical RAM on the R3000. |
| $00000000–$00001FFF | Reserved exchange window and exception vector. Keep application buffers at or above $2000. |
| $1F800000–$1F800098 | Disc and accelerator device registers. These mirror the PTS1 word offsets listed in the main machine reference. |
| $1F800100 | Write any word to yield to the next frame. |
| $1F800104 | Write any word to halt the accelerator. Entering and returning from `pts_main` is supported. |
| $1F800108 | Write exception cause to fault the accelerator. |

The sample supervisor owns shared RAM offsets 0 through 7 for the four little-endian pad words and offset 8 for the heartbeat. It reads the low five bits at offset $100 as a backdrop color input. The R3000-side linked data and BSS start above the supervisor exchange window.

System Check exercises the C program, real SNES PPU, all four pad words, perspective texturing and CD track playback. Start toggles playback. The A button, mapped to C on the default keyboard, changes tracks. The four port indicators grow when each port sends input. The machine monitor accepts a hexadecimal R3000 breakpoint address and can step one instruction.

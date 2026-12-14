# H.A.N.D.S. registers and graphics

The shared RAM, mailbox registers and timings here define the emulator's reconstruction. The fiction names the cartridge and its purpose.

## Host cartridge map

| Address | Read | Write |
|---|---|---|
| $5FF0–$5FF3 | Mail from the accelerator, least significant byte first | — |
| $5FF4–$5FF7 | — | Mail payload for the accelerator, least significant byte first |
| $5FF8 | Shared RAM page | Select page 0–255 |
| $5FF9 | Pending events | — |
| $5FFA | IRQ mask | Set IRQ mask |
| $5FFB | — | Clear pending events for the bits written |
| $5FFC | IRQ level | Set bit 0 to notify the accelerator |
| $6000–$7FFF | Current 8 KiB shared RAM page | Current 8 KiB shared RAM page |

The event bits are mail (bit 0), CD read complete (bit 1) and queued DMA complete (bit 2). A mask gates the level only. Reading a pending event or waking the CPU leaves it set until software acknowledges it. Mail payload registers are latches. Software should wait for a reply before writing a new payload when it needs each message consumed. CD and DMA completion signal both processors.

The PTS1 supervisor implements the cartridge address map directly. Its interrupt disable flag starts set. A program can use CLI and SEI, install an emulation-mode IRQ vector at $FFFE–$FFFF in a 32 KiB supervisor ROM mapped at $8000, and return with RTI. The PTS2 host adapter decides which cartridge hooks its full SNES core exposes.

## Accelerator mailbox

| Word address | Read | Write |
|---|---|---|
| $FFFF0080 | Mail payload from host | — |
| $FFFF0084 | — | Mail payload for host |
| $FFFF0088 | Pending events | — |
| $FFFF008C | Interrupt mask | Set interrupt mask |
| $FFFF0090 | — | Clear pending events for the bits written |
| $FFFF0094 | Interrupt level | Set bit 0 to notify the host |
| $FFFF0098 | Queued DMA bytes remaining | — |

The same event bits apply on both sides. Acceleration code may poll pending bits without enabling an interrupt mask. If the installed CPU supports wired interrupts, the device exposes the masked level as `deck.bridge.accelIRQ`.

## Queued DMA

Command 9 takes the same arguments as command 2. It transfers up to 16384 bytes at the start of each frame. CD sectors already transferred in that frame use the first slots of the shared bus and reduce the available DMA transfer. Queued DMA then yields to the host CPU and accelerator. Its bytes also consume one accelerator cycle each. Overlapping transfers to a later address in the same bank proceed backward to preserve the source.

One DMA operation can be active at a time. A new command 2 or 9 while command 9 is active faults the guest. The destination updates one chunk at a time. Queued DMA to save RAM marks it ready for persistence on completion. The original command 2 continues to copy synchronously at issue while charging the accelerator time budget.

## Textured triangles

Command 10 takes five words starting at the argument register $FFFF0010. The words give the four-byte-aligned vertex descriptor offset in shared RAM, the two-byte-aligned texture offset in shared RAM, the texture width and height in pixels, and the flags.

The descriptor is 60 bytes. It contains three vertices of five little-endian signed 16.16 values each. The values are screen x and y, texture u and v in texels, and reciprocal depth. Flag bit 0 makes $8000 a transparent texel. Flag bit 1 enables reciprocal-depth interpolation and requires positive reciprocal depth at all vertices. Affine mode ignores reciprocal depth. Textures use row-major RGB555. Sampling uses the nearest texel cell and clamps to the texture edge. Either vertex winding draws to the back page. Pixel centers follow the top-left fill rule. The rasterizer charges four cycles per clipped bounding-box pixel for affine interpolation and six for perspective interpolation.

Run `node test-devices.cjs` for the mailbox, banked RAM, supervisor IRQ, DMA arbitration and textured triangle checks.

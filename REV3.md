# Rev 3 development notes

Open **SNES-CD.html** and try **Asset Check**. The 65C816 requests an asset through H.A.N.D.S. The R3000 reads four disc sectors into an 8 KiB staging buffer and submits a queued DMA of a 42-byte record. The SNES takes the reply and uploads the actual tile and palette to its PPU. The scrolling layer, sprite and HDMA continue while the request is busy.

| Input | Action |
|---|---|
| X or controller B | Request the next asset |
| Enter or Start | Switch between expansion sample music and CD music |
| Right Shift or Select | Ask the running program to request Disc 2 |
| Insert Disc 2 | Supply the continuation disc in the same session |

The drive and asset status readouts show the latest service time, sample-chip or CD mode and CD frames held by the data workload. The measured offline test completed a four-sector load plus DMA in nine frames in each music mode. The data request held the CD track for eight of those frames. The return seek is additional and appears separately in the drive status. The chip's three sample voices provide an independent source of music. The service time and working buffers describe this small workload. They leave the adequacy of the 2 MiB RAM open for larger software.

## H.A.N.D.S. window

Use [the Rev 2 SDK](PTS2.md) for accelerator C development and add `--disc-set` when packing a Rev 3 disc. A boot program provides an 8 KiB LoROM SRAM mapping at $70:0000. The first 512 bytes always mirror the first 512 bytes of accelerator RAM. Offsets $0200–$1FFF mirror the same range in an 8 KiB page selected by the SNES guest. For example, page 8 exposes $10200–$11FFF. A page write takes effect for the next SNES frame. Stores during the switching frame still target the page previously exposed.

| SNES offset under $70:0000 | Meaning |
|---|---|
| $01E0–$01E3 | R3000 reply payload, little-endian |
| $01E4–$01E7 | SNES request payload, little-endian |
| $01E8 | Pending events from H.A.N.D.S. |
| $01E9 | Acknowledge the event bits written |
| $01EA | Host event mask |
| $01EB | Write bit 0 to signal a request to the R3000 |
| $01F0 | Page requested, 0–255 |
| $01F1 | Page exposed to the SNES during this frame |

The R3000 uses the existing [H.A.N.D.S. registers](HANDS.md) to acknowledge or signal events. SNES software polls its mailbox in the fixed window. The unmodified Snes9x core exchanges that window once per frame and does not see a physical IRQ pin from H.A.N.D.S. R3000-side events can assert its IP2 line. Cycle-level arbitration across the two processors would require a deeper adapter.

[sdk/asset_check.c](sdk/asset_check.c) and [bridge_v3_rom.py](bridge_v3_rom.py) define the diagnostic protocol. Request sequence and asset ID occupy $110 and $111. The R3000 responds with the sequence at $112 and transfers the record through page 8. The SNES acknowledges the applied sequence at $114. The sample app allows one outstanding request, records a service time at $118 and reports errors at $124.

## Drive and media

[DRIVE.md](DRIVE.md) describes the drive state, seek model, registers and media events. Data reads and CD-DA compete for one head. A load freezes CD-DA at its current sample offset, then the head seeks back and playback resumes there. The timing model is an engineering choice. Matsui attributes the split between CD tracks and chip music in early releases to disc capacity. The fiction does establish multi-disc games.

Use the same nonzero set ID and a different nonzero media ID for each disc. For example,

```powershell
python sdk.py pack demo.n32 supervisor.sfc disc1.ptscd --pts2 --disc-set 0x1234 --id 1 --title "Demo Disc 1"
python sdk.py pack - - disc2.ptscd --continuation --disc-set 0x1234 --id 2 --title "Demo Disc 2" --data assets.bin --data-lba 32
```

The guest latches its expected media ID with command 16. The browser's **Swap disc…** control mounts media into the running system. **Open disc…** in the main dropdown boots a new session. A continuation needs its first disc to boot. Existing PTS1 and Rev 2 PTS2 discs keep their prior timing and save behavior.

## Graphics

[GRAPHICS.md](GRAPHICS.md) gives the controlled measurements for perspective correction, affine mapping and subdivided affine geometry. Keep the raster timing policy and memory sizes provisional. The benchmark includes actual guest command submission and exposes the tradeoff between texture error and frame cost. Projection, visibility work and texture bandwidth need separate measurements.

## Verification

Run `node test-banked-host.cjs`, `node test-drive.cjs`, `node benchmark-graphics.cjs` and `python browser_rev3.py`. The offline browser test checks that the native SNES output changes, the mailbox completes under both music modes, the wrong disc is rejected, and a continuation disc changes the visible asset while keeping both processors and the save object. `python browser_test.py` verifies the older discs and cartridge path.

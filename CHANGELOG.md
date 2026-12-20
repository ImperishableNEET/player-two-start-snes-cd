# v0.4.0 · Crystal Sea — Spring Tide

[Play Crystal Sea](https://imperishableneet.github.io/player-two-start-snes-cd/crystal-sea.html) · [Watch the full secret route](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.4.0/Crystal-Sea-Spring-Tide-Full-Secret.mp4)

Collect three lenses underwater and reach the beacon above the dome. At 1:16 in the video, a Spring Tide bubble catches a missed jump. Hold Jump on contact to reach the upper path.

- Open Crystal-Sea.html offline or mount Crystal-Sea.ptscd in the emulator.
- Use the D-pad or arrows to move, B or Z to jump and Y or X to run. Tap Jump repeatedly to swim.
- The source archive includes editable sprite sheets, the guest, original art and music generators, movement studies and replay tools. Extract it into the v0.4.0 console checkout.
- The renderer went from roughly 28 to 57 FPS through sprite clipping and faster terrain, panorama and HUD copies. The finished routes average 57.1 and 55.7 emulated FPS.

The browser bundle includes the Snes9x runtime under its noncommercial licence. See LICENSES.md for distribution notices.

# After v0.3.0 · Doom repository split

[SNES-CD Doom](https://github.com/ImperishableNEET/snes-cd-doom) now owns the guest, renderer, disc builder, public Freedoom content and replay fixtures. The console pins the port at its original path so the hardware tests continue to use the same files. Run **git submodule update --init --recursive** after pulling. The move changes source distribution only. Hardware, timings and Contract v1 remain unchanged.

# v0.3.0 · Tidebreak and the indexed sprite renderer

Changes since [v0.2.0](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/tag/v0.2.0). The [release files](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/tag/v0.3.0) contain the new Tidebreak player and disc, a rebuilt Freedoom opening level with its full FM-rendered soundtrack, track index, notices and SHA-256 checksums. The console, Claude demo and SDK remain available from [v0.1.0](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/tag/v0.1.0). The README video shows the earlier v0.2.0 build.

## Tidebreak · Offshore Division

Try the upper walkway first. The approach to the stairs tests short sight lines and stacked walls. Looking down the flooded channel exposes much more sky and reflected scenery. The two views respond differently to the renderer changes.

* The new instrument strips use guest-drawn pixel lettering with a contrasting backing. The weapon and sentries are compiled into runs of opaque pixels by row and column respectively, so transparent gaps need no drawing jobs.
* The guest records wall coverage before drawing the background. It skips hidden water, sky and sun reflections, reuses visible stretches of water across columns and clips the reflected view. The wall queue reserves 345,600 bytes inside the existing 2 MiB.
* Reciprocal and texture-step tables move repeated division into the builder. The guest retains integer rounding. The compiler now runs at -O2 with the automatic N32 branch-delay scheduler. The hardware still charges for every executed instruction and submitted job.
* Keyboard fire moved from Space to F, Z or Ctrl. Space now jumps alongside E. Q/R and left/right turn, W/S and up/down move, A/D strafe. Mouse capture adds horizontal turning, left fire and right jump. Esc releases the pointer. The player carries motion and click counters over the existing controller ports.

### What the benchmark means

| Guest stage | Fresh pictures per emulated second | Maximum gap in ticks |
| --- | ---: | ---: |
| Opaque strips, before coverage work | 16.04 | 5 |
| Visible background only | 17.30 | 5 |
| Exact division tables | 19.97 | 4 |
| Water runs and reflection clipping | 20.37 | 4 |

These are successive experiments after the first strip rewrite, **not** a direct speed ratio against v0.2.0. The timed route lasts 763 display ticks. At close range it still averages 17 FPS. Browser scheduling and actual wall time can differ. The fixed-input run uses a separate clock so faster frames cannot change the camera used for comparison.

[Detailed timings, memory costs and reproduction steps](tidebreak/precision/REPORT.md) cover 457 traversal pictures and 318 combat and exit pictures. The checks cover all 64,000 indexed pixels, 768 palette bytes and nine telemetry fields. The two reference files let a fresh build repeat those checks without distributing a second executable.

## Freedoom and Doom engine

The public build now applies [direct opaque sprite submission](https://github.com/ImperishableNEET/snes-cd-doom/blob/940f0800f3ee8cc77d3745d9ea3e9659771b5098/opaque_sprite.py) after the accelerator transform when campaign stability is enabled. Each sprite column reads its original patch posts, computes the clip bounds once and emits command 18 jobs directly. This preserves sampling origin, clipping, colormap, order and the existing 128-entry queue. Fuzz, translated columns, low detail and masked walls retain their old paths.

The public disc contains Freedoom Phase 1 E1M1. Use the file picker with the extracted disc and enable sound. The full score set uses Freedoom GENMIDI instruments and FM synthesis, with no external sample bank. The soundtrack accounts for most of the download. The map-specific retail experiments below are documented for engineering context only.

### Isolated renderer measurements

| Local test scene | Matched read-free pictures | CPU cycles saved per picture |
| --- | ---: | ---: |
| Hangar | 107 | 17,007 |
| Suburbs start | 81 | 6,754 |
| Suburbs crowded room | 11 | 184,453 |

The crowded-room test presented 33 instead of 29 pictures in six emulated seconds. Across the fixed tests, 223 images with palettes, 636 state checkpoints and all raster and upload charges matched. The test executable cost 1,072 extra bytes of zone capacity. These measurements isolate CPU submission costs. They do not predict Freedoom frame rates or eliminate optical stalls.

## Campaign research since the last release

The private campaign builder can now regenerate two resident packs after a clean cache rebuild. It checks the virtual WAD identity, reconstructs compressed blocks and baked walls, verifies the prefix digest and relocates the optical data and sample addresses. An unfamiliar WAD uses the optical path. Cache fingerprints include the recipes and compiler dependencies. No retail recipes, map data, cache discs or campaign launcher are distributed here.

* **E1M3** keeps a pair of related wall textures together to avoid repeated reconstruction within a picture. This targets CPU time spent decoding walls as well as pressure on the allocator.
* **E1M6** combines pooled actors, high cache placement that preserves the allocator search position, shared scratch storage and ten resident sprite entries. The late fight originally exposed three separate read bursts across two routes. The final pack kept the same 690,176-byte budget. The former 129-tick burst took nine ticks and no optical reads at that point.
* The difficulty baseline is Ultra-Violence. The following clean-cache replays reached the exit and matched the previously promoted discs byte for byte. State and picture counts compare the rebuild to those same promoted builds. Different draw schedules can produce different natural frame histories.

| UV route | 35 Hz checkpoints | Indexed pictures | Worst gap at 60 Hz | Music underruns |
| --- | ---: | ---: | ---: | ---: |
| E1M3 | 4,737 | 1,141 | 65 ticks | 1 |
| E1M6 main | 5,710 | 1,476 | 90 ticks | 2 |
| E1M6 alternate | 6,507 | 1,626 | 72 ticks | 2 |

The 15-tick goal remains unmet on these routes. A successful rebuild and exact replay establish reproducibility, not smooth playback. The largest remaining gap is 1.5 seconds.

## Compatibility and verification

Contract v1 remains frozen. All 22 checks passed with the public fixtures. No machine, CPU, audio device, drive timing, RAM limit or register changes are required. Follow the [root build instructions](README.md#build) for the console and Freedoom, and the [Tidebreak guide](tidebreak/README.md) for the raycaster. Verify downloads against SHA256SUMS.txt before opening local HTML.

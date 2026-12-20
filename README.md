# Player Two Start SNES-CD

[![SNES-CD demo title screen](docs/claude-demo-title.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html)

A noncommercial emulator and SDK for the fictional SNES-CD imagined by RySenkari and Nivek in [Player Two Start](https://www.alternatehistory.com/forum/threads/player-two-start-an-snes-cd-timeline.280151/). The emulated 21.477 MHz accelerator, H.A.N.D.S. cartridge interface and shared optical drive are engineering interpretations of the story. This project is unaffiliated with the authors or the hardware companies.

The authors also posted a [collected edition of Player Two Start](https://www.alternatehistory.com/forum/threads/player-two-start.381232/).

[**What changed in v0.4.0**](CHANGELOG.md) · [Downloads and checksums](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/tag/v0.4.0)

## Crystal Sea · Spring Tide

[**Play in your browser**](https://imperishableneet.github.io/player-two-start-snes-cd/crystal-sea.html) · [Secret-route video](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.4.0/Crystal-Sea-Spring-Tide-Full-Secret.mp4) · [Disc](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.4.0/Crystal-Sea.ptscd) · [Offline player](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.4.0/Crystal-Sea.html) · [Source and sprite sheets](crystal-sea/)

[![A bubble catches a missed jump in Dynamo Hall](docs/crystal-sea.gif)](https://imperishableneet.github.io/player-two-start-snes-cd/crystal-sea.html)

Swim through the reef, recover three lenses and climb the glass dome. Land on a bubble and hold Jump to rebound onto the pink walkways. Seven hidden crystals light the secret beacon.

The R3000 draws a 320 × 200 indexed picture for 320 × 224 output. Two CD tracks accompany the reef and dome. The [recorded routes](crystal-sea/AUDIT.md) averaged 57.1 and 55.7 FPS under Contract v1.

## Tidebreak · Offshore Division

[**Play in your browser**](https://imperishableneet.github.io/player-two-start-snes-cd/tidebreak.html) · [v0.2.0 gameplay video](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.2.0/Tidebreak.mp4) · [Disc](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.3.0/Tidebreak.ptscd) · [Offline player](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.3.0/Tidebreak.html) · [Source and build guide](tidebreak/)

[![Tidebreak moving from the flooded channel to the upper walkway](docs/tidebreak.gif)](https://imperishableneet.github.io/player-two-start-snes-cd/tidebreak.html)

Climb the hazard-striped steps to cross the bridge or wade underneath it. Destroy five sentries to open the eastern floodgate. The R3000 casts the rays and the indexed raster hardware draws the walls, water and reflections.

Click **Start + Audio**. Use **W/S** to move, **Q/R** or **←/→** to turn, **A/D** to strafe, **F/Z/Ctrl** to fire and **E/Space** to jump. Click the view for mouse aiming, left-click to fire and right-click to jump. Esc releases capture.

## SNES-CD Demo

[Play Claude's SNES-CD demo in your browser](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html). The 64-second presentation runs on the emulated accelerator and follows its original CD-audio soundtrack. [Demo source and build instructions](demo/README.md)

| Flight over islands | Perspective-textured torus |
|---|---|
| [![Flight over islands in the SNES-CD demo](docs/claude-demo-flight.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html) | [![Perspective-textured torus in the SNES-CD demo](docs/claude-demo-torus.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html) |

## Hardware specs

These are the emulator's specifications for the fictional console. [Contract v1](contract/CONTRACT.md) defines the exact behavior and timing.

| Component | Specification |
|---|---|
| Base console | SNES 65C816, PPU and SPC700, emulated with Snes9x. A LoROM program supervises the add-on. |
| CD accelerator | Little-endian MIPS I, R3000-compatible, at **21.477 MHz**. The timing model budgets 357,950 cycles per 60 Hz display tick. |
| Memory | **2 MiB** accelerator RAM, **512 KiB** video memory, **256 KiB** sample RAM and **32 KiB** persistent save RAM per disc identity. |
| H.A.N.D.S. | Banked **8 KiB** shared cartridge window with mailbox, events and queued DMA. |
| Video | Double-buffered RGB555 expansion plane at **256 × 224** by default or **320 × 224**, with a composited SNES picture. Hardware commands cover blits, textured triangles and indexed columns and spans. |
| CD drive | One head shared by data and audio, with modeled seek delays and **300 KiB/s** data transfers. |
| Audio | **44.1 kHz, 16-bit stereo CD audio** and a separate **16-voice** 8-bit PCM mixer with per-voice volume and pan. |
| Input | Four controller ports through the SNES multitap. |

## SNES-CD Doom

[**Doom has its own repository**](https://github.com/ImperishableNEET/snes-cd-doom) for the GPL guest, disc builder, Freedoom demo, test fixtures and port issues. This kit pins a tested commit as the **doom-check** submodule. The emulator, SDK, Tidebreak and frozen Contract v1 stay here. Existing releases still contain their original sources.


Download `Freedoom.html` and `freedoom-e1m1.ptscd` from the [release](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/tag/v0.3.0). Open the HTML, select the disc file and click **Enable audio**. The browser reads the disc locally. The player shows the movement, fire, use and retry controls. The playable guest includes Freedoom Phase 1's opening map. The disc includes the complete set of musical score lumps from the bundled Freedoom Phase 1 IWAD as stereo CD-audio tracks, including the title cue. See `CD-TRACKS.json` in the release.

The CD music is FM-synthesized from Freedoom's own scores and GENMIDI instruments. No sampled instrument bank or commercial music recordings are used. The disc is about 1.18 GB because the emulated drive reads uncompressed PCM. Use a desktop browser with sufficient free memory.

## Build

Clone with submodules for the Doom fixtures, Freedoom and the presentation demo’s shared audio code. Existing checkouts can run the second command after pulling. GitHub source ZIPs omit submodule contents.

~~~sh
git clone --recurse-submodules https://github.com/ImperishableNEET/player-two-start-snes-cd.git
~~~

From the repository root:

~~~sh
git submodule update --init --recursive
~~~

Use Python 3.10 or newer, Node.js, Zig 0.13 and, for the emulator demo art builder, Pillow 10.1 or newer and NumPy. Put `zig` on PATH or set `ZIG` to the executable.

```sh
python -m pip install Pillow numpy
python build.py
python doom-check/build.py --rev4 --accelerate --out doom-check/rev4
node contract/test-contract.cjs .
python build_freedoom.py
```

The first build generates the emulator shell and original demo discs. The second generates the Freedoom-derived Relay Service fixtures used by the unchanged Contract v1 tests. The final command builds the release disc and HTML into `out/`. Rendering all CD tracks takes longer than compiling the guest. See [the SDK guide](PTS2.md), [Contract v1](contract/CONTRACT.md) and [the research notes](research/README.md).

## Licences

The emulator and original standalone tools retain the [MIT notice](LICENSE-N32). The Doom port, corresponding engine source and discs containing that engine are distributed under [GPL-2.0](https://github.com/ImperishableNEET/snes-cd-doom/blob/940f0800f3ee8cc77d3745d9ea3e9659771b5098/COPYING). [Freedoom's licence](https://github.com/ImperishableNEET/snes-cd-doom/blob/940f0800f3ee8cc77d3745d9ea3e9659771b5098/vendor/freedoom/COPYING.txt) and credit files accompany its assets, scores and FM render. The independent SNES cartridge runtime uses the unchanged Snes9x WASM build under its [noncommercial redistribution licence](snes-vendor/LICENSE). See [the core provenance and notices](snes-vendor/README.md) and [the manifest](MANIFEST.md).


## Related projects

[Nintendo Playstation](https://imperishableneet.github.io/player-two-start-nintendo-playstation/) · [Compatibility lab](https://imperishableneet.github.io/player-two-start-nintendo-playstation/Compatibility/Report.html) · [Ultra Nintendo](https://imperishableneet.github.io/player-two-start-ultra-nintendo/) · [Field Station 32 (N32)](https://imperishableneet.github.io/field-station-32/) · [Theseus Field Copy](https://imperishableneet.github.io/theseus-field-copy/)

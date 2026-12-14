# Player Two Start SNES-CD

A noncommercial emulator and SDK for the fictional SNES-CD imagined by RySenkari and Nivek in [Player Two Start](https://www.alternatehistory.com/forum/threads/player-two-start.381232/). The emulated 21.477 MHz accelerator, H.A.N.D.S. cartridge interface and shared optical drive are engineering interpretations of the story. This project is unaffiliated with the authors or the hardware companies.

## SNES-CD Demo

[Play Claude's SNES-CD demo in your browser](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html). The 64-second presentation runs on the emulated accelerator and follows its original CD-audio soundtrack. [Demo source and build instructions](demo/README.md)

[![SNES-CD demo title screen](docs/claude-demo-title.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html)

| Flight over islands | Perspective-textured torus |
|---|---|
| [![Flight over islands in the SNES-CD demo](docs/claude-demo-flight.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html) | [![Perspective-textured torus in the SNES-CD demo](docs/claude-demo-torus.png)](https://imperishableneet.github.io/player-two-start-snes-cd/demo.html) |

## Play

Download `Freedoom.html` and `freedoom-e1m1.ptscd` from the [release](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/latest). Open the HTML, select the disc file and click **Enable audio**. The browser reads the disc locally. The player shows the movement, fire, use and retry controls. The playable guest includes Freedoom Phase 1's opening map. The disc includes the complete set of musical score lumps from the bundled Freedoom Phase 1 IWAD as stereo CD-audio tracks, including the title cue. See `CD-TRACKS.json` in the release.

The CD music is FM-synthesized from Freedoom's own scores and GENMIDI instruments. No sampled instrument bank or commercial music recordings are used. The disc is about 1.18 GB because the emulated drive reads uncompressed PCM. Use a desktop browser with sufficient free memory.

## Build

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

The emulator and original standalone tools retain the [MIT notice](LICENSE-N32). The Doom port, corresponding engine source and discs containing that engine are distributed under [GPL-2.0](doom-check/COPYING). [Freedoom's licence](doom-check/vendor/freedoom/COPYING.txt) and credit files accompany its assets, scores and FM render. The independent SNES cartridge runtime uses the unchanged Snes9x WASM build under its [noncommercial redistribution licence](snes-vendor/LICENSE). See [the core provenance and notices](snes-vendor/README.md) and [the manifest](MANIFEST.md).

# Research updates and cross-checks

## Neo Geo

The original Doom64KB report describes Frenkel Smeijers's released FIX-layer build and the early sprite PR. Felipe Sabino's subsequent July 28 fork packages all nine shareware maps, full Episode 1 music, and 52 sound effects. It can display 40×28, 53×37 or 80×56 logical pixels and swaps sprite-control sets at VBlank. E1M1 and E1M8 use direct actor pools. The other maps activate and hibernate eligible actors according to distance and update that pool every eight tics. This preserves map populations with altered residency semantics. On six fixed E1M2 cameras, the author's end-to-end figures were 15.407, 12.529 and 8.459 FPS at low, medium and high detail in GnGeo at stock emulated clocks. The release flags physical testing as unverified. [July release](https://github.com/sabino/Doom64KB/releases/tag/v20260728-shareware) · [Pinned source and methodology](https://github.com/sabino/Doom64KB/blob/66b752c8d24b8afe12ef602ae8c81ef4814b27de/README.md)

## Classic Doom on N64

Hamltoe's DOOM-N64 v1.2.4 is another native classic Doom port with Tiny3D/libdragon, a shareware release, runtime SD-card WAD browsing, and two- to four-player split-screen with interpolated presentation. The author's 36.8→45.1 FPS figure belongs to that release's own comparison. It is useful as a lead on renderer/audio scheduling and split-screen, without establishing fidelity or a route-matched comparison for this kit. [Source and WAD browser](https://github.com/hamltoe/DOOM-N64) · [v1.2.4 notes](https://github.com/hamltoe/DOOM-N64/releases/tag/v1.2.4)

## How to read the measurements

Game tics, fresh frames on physical hardware, emulated video ticks, and animation interpolated between tics measure different things. Use the original reports for their exact test environment. The SNES-CD Phase 4 route results attach a 35 Hz state checkpoint and 320×200 indexed source plus palette to the same tic. The FPS is the emulated time to produce new pictures, and browser callback and paint pacing need separate data. The contract supports 320-wide scanout. The timed Phase 4 build uses 256×224 scanout.

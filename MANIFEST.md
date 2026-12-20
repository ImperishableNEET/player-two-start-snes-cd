## v0.4.0 Crystal Sea additions

Original game, build tools, source art, measurements and replays

- crystal-sea/sprites/critters.png
- crystal-sea/sprites/lens.png
- crystal-sea/sprites/swimmer.png
- crystal-sea/build.py
- crystal-sea/controls.js
- crystal-sea/face.html
- crystal-sea/level.py
- crystal-sea/scenery.py
- crystal-sea/README.md
- crystal-sea/SWIMMING.md
- crystal-sea/RUNNING-JUMPING.md
- crystal-sea/RUNNING-JUMP-AIR.md
- crystal-sea/rebuild.cmd
- crystal-sea/record.py
- crystal-sea/route.js
- crystal-sea/route.json
- crystal-sea/upper.js
- crystal-sea/upper.json
- crystal-sea/sea.c
- crystal-sea/test.py
- crystal-sea/test_upper.py
- crystal-sea/benchmark.py
- crystal-sea/test_player.py
- crystal-sea/AUDIT.md
- crystal-sea/test_flow.py
- crystal-sea/spring_clip.py
- crystal-sea/record_secret.py

Gameplay preview in docs/crystal-sea.gif. Pages serves crystal-sea.html. Release files include Crystal-Sea-source.zip, Crystal-Sea-Spring-Tide-Full-Secret.mp4, Crystal-Sea.html, Crystal-Sea.ptscd, SHA256SUMS.txt. The distribution excludes local cartridge images, cartridge captures and private reference tooling.

# Release manifest

## Repository split after v0.3.0

The doom-check entries below are now supplied by the [pinned Doom submodule](https://github.com/ImperishableNEET/snes-cd-doom/tree/940f0800f3ee8cc77d3745d9ea3e9659771b5098). The .gitmodules file records the URL. The original release manifests and downloads remain valid. The submodule adds its own README.md, .gitattributes, .gitignore, build_freedoom.py and run.py for standalone use. The parent build_freedoom.py remains the integrated kit entry point.

## Repository files

Only these files enter the public source history.

| File | Reason |
|---|---|
| `.gitattributes` | Emulator source, original demo source, notice, test or project documentation |
| `.gitignore` | Emulator source, original demo source, notice, test or project documentation |
| `DRIVE.md` | Emulator source, original demo source, notice, test or project documentation |
| `GRAPHICS.md` | Emulator source, original demo source, notice, test or project documentation |
| `HANDS.md` | Emulator source, original demo source, notice, test or project documentation |
| `LICENSE-FS32` | Emulator source, original demo source, notice, test or project documentation |
| `LICENSE-N32` | Emulator source, original demo source, notice, test or project documentation |
| `LICENSES.md` | Emulator source, original demo source, notice, test or project documentation |
| `MANIFEST.md` | Emulator source, original demo source, notice, test or project documentation |
| `PTS2.md` | Emulator source, original demo source, notice, test or project documentation |
| `README.md` | Emulator source, original demo source, notice, test or project documentation |
| `REV3.md` | Emulator source, original demo source, notice, test or project documentation |
| `art.py` | Emulator source, original demo source, notice, test or project documentation |
| `bridge_rom.py` | Emulator source, original demo source, notice, test or project documentation |
| `bridge_v3_rom.py` | Emulator source, original demo source, notice, test or project documentation |
| `build.py` | Emulator source, original demo source, notice, test or project documentation |
| `build_freedoom.py` | Emulator source, original demo source, notice, test or project documentation |
| `build_r3000.py` | Emulator source, original demo source, notice, test or project documentation |
| `cartridge-ui.js` | Emulator source, original demo source, notice, test or project documentation |
| `cd-audio.js` | Emulator source, original demo source, notice, test or project documentation |
| `contract/CONTRACT.md` | Contract v1 or its unchanged test |
| `contract/contract-v1-reference.patch` | Contract v1 or its unchanged test |
| `contract/test-contract.cjs` | Contract v1 or its unchanged test |
| `cpu.js` | Emulator source, original demo source, notice, test or project documentation |
| `doom-check/COPYING` | Doom guest, test fixture source or public build tooling |
| `doom-check/boot_headers.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/build.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/compact_geometry.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_engine.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_guest.c` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_pack.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_reader.c` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_reader.h` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_sound.c` | Doom guest, test fixture source or public build tooling |
| `doom-check/e1m1_sound.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/guest_caches.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/level.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/phase14/division_patch.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/phase15/visplane_patch.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/phase4/walls.h` | Doom guest, test fixture source or public build tooling |
| `doom-check/phase4_engine.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/platform.c` | Doom guest, test fixture source or public build tooling |
| `doom-check/player-audio.js` | Doom guest, test fixture source or public build tooling |
| `doom-check/player.js` | Doom guest, test fixture source or public build tooling |
| `doom-check/profile_engine.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/public_player.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/raster.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/render-score.cjs` | Doom guest, test fixture source or public build tooling |
| `doom-check/replay.cjs` | Doom guest, test fixture source or public build tooling |
| `doom-check/screen.html` | Doom guest, test fixture source or public build tooling |
| `doom-check/test-rev4.cjs` | Doom guest, test fixture source or public build tooling |
| `doom-check/timing.py` | Doom guest, test fixture source or public build tooling |
| `doom-check/vendor/freedoom/COPYING.txt` | Official Freedoom asset or its accompanying notices |
| `doom-check/vendor/freedoom/CREDITS-MUSIC.txt` | Official Freedoom asset or its accompanying notices |
| `doom-check/vendor/freedoom/CREDITS.txt` | Official Freedoom asset or its accompanying notices |
| `doom-check/vendor/freedoom/freedoom1.wad` | Official Freedoom asset or its accompanying notices |
| `doom-check/vendor/n32-doom/COPYING` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/README.md` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/iwad/build-engine.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/iwad/fs32-blood.c` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/iwad/fs32-blood.h` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/iwad/midi.js` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/iwad/wasmdoom-music-fs32.wasm` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/build.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/clip_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/fast_raster.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/fixed.c` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/flat_atlas.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/hot_loops.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/hud_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/kernel_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/masked_batch.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/mem_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/plane_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/raster_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/schedule_mips.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/segment_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/sight_fov.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/sky_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/sprite_batch.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/sprite_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/subsector_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/wall_batch.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/n32-doom/n32/wall_opt.py` | Corresponding engine source, FM tool or build dependency |
| `doom-check/vendor/public-build/wasmdoom-v0.0.2-source.tar.gz` | Corresponding engine source, FM tool or build dependency |
| `drive-ui.js` | Emulator source, original demo source, notice, test or project documentation |
| `machine.js` | Emulator source, original demo source, notice, test or project documentation |
| `panel.js` | Emulator source, original demo source, notice, test or project documentation |
| `pts2-host.js` | Emulator source, original demo source, notice, test or project documentation |
| `r3000-bus.js` | Emulator source, original demo source, notice, test or project documentation |
| `r3000.js` | Emulator source, original demo source, notice, test or project documentation |
| `research/01 - SNES and Randy Linden.md` | Public-facing research or fiction attribution |
| `research/02 - Atari Jaguar.md` | Public-facing research or fiction attribution |
| `research/03 - PlayStation.md` | Public-facing research or fiction attribution |
| `research/04 - Sega 32X and CD.md` | Public-facing research or fiction attribution |
| `research/05 - Sega Saturn.md` | Public-facing research or fiction attribution |
| `research/06 - 3DO.md` | Public-facing research or fiction attribution |
| `research/07 - Neo Geo.md` | Public-facing research or fiction attribution |
| `research/08 - N64 and GBA.md` | Public-facing research or fiction attribution |
| `research/09 - Research updates.md` | Public-facing research or fiction attribution |
| `research/ASTRA.md` | Public-facing research or fiction attribution |
| `research/Player Two Start dossier.md` | Public-facing research or fiction attribution |
| `research/README.md` | Public-facing research or fiction attribution |
| `research/fs32-doom-console-ports.md` | Public-facing research or fiction attribution |
| `research/fs32-doom-demoscene.md` | Public-facing research or fiction attribution |
| `sample-voice.js` | Emulator source, original demo source, notice, test or project documentation |
| `sdk.py` | Emulator source, original demo source, notice, test or project documentation |
| `sdk/README.md` | SDK source, documentation or original test fixture |
| `sdk/asset_check.c` | SDK source, documentation or original test fixture |
| `sdk/asset_check.n32` | SDK source, documentation or original test fixture |
| `sdk/crt0.S` | SDK source, documentation or original test fixture |
| `sdk/diagnostic.c` | SDK source, documentation or original test fixture |
| `sdk/diagnostic.n32` | SDK source, documentation or original test fixture |
| `sdk/pts_cd.h` | SDK source, documentation or original test fixture |
| `sdk/r3000-ram.ld` | SDK source, documentation or original test fixture |
| `sdk/r3000.ld` | SDK source, documentation or original test fixture |
| `sdk/runtime.c` | SDK source, documentation or original test fixture |
| `shell.html` | Emulator source, original demo source, notice, test or project documentation |
| `snes-base.js` | Emulator source, original demo source, notice, test or project documentation |
| `snes-vendor/LICENSE` | Snes9x binary, provenance or required licence notice |
| `snes-vendor/README.md` | Snes9x binary, provenance or required licence notice |
| `snes-vendor/snes9x.js` | Snes9x binary, provenance or required licence notice |
| `snes-vendor/snes9x.wasm` | Snes9x binary, provenance or required licence notice |
| `snes_build.py` | Emulator source, original demo source, notice, test or project documentation |
| `test-banked-host.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `test-cd-audio.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `test-devices.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `test-drive.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `test-r3000.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `test.cjs` | Emulator source, original demo source, notice, test or project documentation |
| `demo/LICENSE-fonts.txt` | Claude demo source, dependency notice, or original demo capture |
| `demo/README.md` | Claude demo source, dependency notice, or original demo capture |
| `demo/build.py` | Claude demo source, dependency notice, or original demo capture |
| `demo/player.js` | Claude demo source, dependency notice, or original demo capture |
| `demo/screen.html` | Claude demo source, dependency notice, or original demo capture |
| `demo/src/demo.c` | Claude demo source, dependency notice, or original demo capture |
| `demo/tools/assets.py` | Claude demo source, dependency notice, or original demo capture |
| `demo/tools/music.py` | Claude demo source, dependency notice, or original demo capture |
| `demo/tools/run.cjs` | Claude demo source, dependency notice, or original demo capture |
| `demo/tools/topng.py` | Claude demo source, dependency notice, or original demo capture |
| `docs/claude-demo-flight.png` | Claude demo source, dependency notice, or original demo capture |
| `docs/claude-demo-title.png` | Fully revealed title frame used as the README cover |
| `docs/claude-demo-torus.png` | Claude demo source, dependency notice, or original demo capture |
| `docs/tidebreak.gif` | Short gameplay preview |
| `tidebreak/README.md` | Controls and build guide |
| `tidebreak/face.html` | Browser shell |
| `tidebreak/forge.py` | Asset creation and disc builder |
| `tidebreak/tide.c` | R3000 guest |
| `tidebreak/record.py` | Replay capture and stereo mix |
| `tidebreak/tour.py` | Automated route checks |
| `tidebreak/check.py` | Browser smoke test |

## Release files

| File | Reason |
|---|---|
| `freedoom-e1m1.ptscd` | The GPL-2.0 Freedoom demo disc, with its 41 FM CD audio tracks |
| `Freedoom.html` | Playable local-disc browser page |
| `SNES-CD.html` | Emulator page with original hardware demos |
| `Demo.html` | Self-contained original Claude demo player |
| `snes-cd-demo.ptscd` | Original demo disc with procedurally generated assets and audio |
| `CD-TRACKS.json` | Complete score-to-CD-track mapping |
| `RELEASE-NOTICES.zip` | MIT, GPL-2.0, Freedoom and Snes9x notices accompanying the binaries |
| `SHA256SUMS.txt` | Hashes of the release downloads |

Freedoom Phase 1 was verified byte-for-byte against the official [Freedoom 0.13.0 release](https://github.com/freedoom/freedoom/releases/tag/v0.13.0). The source archive contains upstream engine and OPL sources and omits upstream site graphics. The Snes9x WASM and loader came from the pinned upstream release described in its notice.

### Tidebreak v0.2.0

| File | Reason |
|---|---|
| Tidebreak.html | Offline emulator with the game embedded |
| Tidebreak.ptscd | Standalone disc with original audio |
| Tidebreak.mp4 | Gameplay capture |
| SHA256SUMS.txt | Integrity checks for all three downloads |

## GitHub Pages files

| File | Reason |
|---|---|
| `index.html` | The same Freedoom browser player as the `Freedoom.html` release file |
| `demo.html` | The same self-contained Claude demo as the `Demo.html` release file |
| `.nojekyll` | Serve generated pages directly |
| tidebreak.html | Identical to the Tidebreak offline player |

## Excluded files

- All commercial IWADs and PWADs, game files and recordings derived from them, and all campaign cache discs.
- The private collection player and its configuration, and all captured or rendered frames of retail maps.
- Hulshult, Sound Bulb and DoomMetal recordings, sampled music banks and recordings of unverified redistribution status.
- Full Player Two Start, Massively Multiplayer and Battle Royale fiction source texts and PDFs. The public dossier is a short research summary.
- The private working tree's history, saved build trees, private operational notes, handoff archives, logs and raw measurement artifacts. The public history starts here.
- Large generated files are released separately. Regenerated Contract fixtures are local build products.
- Browser runtime uses of `/home/web_user` in the unchanged upstream Emscripten loader refer to the emulated filesystem. Upstream names and contact addresses in required licence notices and upstream credits are retained as attribution. Personal workspace paths, private addresses and credentials are excluded.

## v0.3.0 additions and replacements

| File | Purpose |
| --- | --- |
| CHANGELOG.md | Release history and local test results |
| doom-check/opaque_sprite.py | GPL Doom guest transform used by build.py |
| tidebreak/mouse.js, tidebreak/mouse_test.py | Pointer controls and browser test |
| tidebreak/schedule_mips.py | N32 branch-delay scheduler used by forge.py |
| tidebreak/bench.py, tidebreak/compare.py | Timing and fixed replay tools |
| tidebreak/precision/REPORT.md | Measurements and methodology |
| tidebreak/precision/fixed-reference.json, tidebreak/precision/exit-reference.json | Original-demo verification hashes, input and guest telemetry |
| tidebreak/release-fps.json | Timed release run |

Updated in place: README.md, MANIFEST.md, doom-check/build.py, tidebreak/README.md, tidebreak/check.py, tidebreak/face.html, tidebreak/forge.py and tidebreak/tide.c. Pages replaces tidebreak.html. The release includes Tidebreak.html, Tidebreak.ptscd, Freedoom.html, freedoom-e1m1.ptscd, CD-TRACKS.json, RELEASE-NOTICES.zip and SHA256SUMS.txt. The original video and unchanged console demo assets remain on earlier releases. Commercial-map residency profiles and their generated data remain excluded.

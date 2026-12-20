# Spring Tide

| Route | Flips / ticks | FPS | Max gap | Retries before / after |
|---|---:|---:|---:|---:|
| Standard | 5311 / 5585 | 57.06 | 2 ticks | 1 / 1 |
| Secret | 5099 / 5497 | 55.66 | 2 ticks | 8 / 1 |

The original feedback controllers completed both routes. The standard route never touched a bubble. On the secret route the player bounced at x=9170 under the third walkway and finished with all seven crystals. A separate run released Jump during descent, rebounded at -1090 instead of -1510 and landed at x=9268. These are emulated rates and automated play, not human difficulty measurements. The paths differ, so the retry change cannot be attributed solely to the bubble. The renderer now skips offscreen terrain columns and uses opaque word copies at clipped edges. Contract v1 passed 22/22.

Run python test_flow.py route and python test_flow.py upper from this folder for current counters. The short MP4 uses the recorded upper-route inputs with the dome score and reconstructed sound effects.

# Enemy and level revision

| Replay | Flips / ticks | FPS | Worst gap in ticks |
|---|---:|---:|---:|
| route | 5329 / 5585 | 57.25 | 2 |
| upper | 7468 / 7874 | 56.91 | 3 |

The standard replay took one retry. The upper replay took eight, including repeated falls around the third raised walkway. Both won with all three lenses and the upper replay collected all seven crystals. These are feedback-driven runs with different paths and pickups from the prior revision. Contract v1 passed 22/22. The frame comparisons below apply only to the previous renderer audit.

# Previous renderer audit

Contract v1 passed 22/22. Only demo code and tools changed.

| Route | Original flips / ticks | New flips / ticks | Original FPS | New FPS | CPU cycles per picture before / after |
|---|---:|---:|---:|---:|---:|
| Lower | 3066 / 6444 | 4876 / 5131 | 28.55 | 57.02 | 477492 / 181717 |
| Secret | 3087 / 6493 | 5356 / 5678 | 28.53 | 56.60 | 478471 / 182981 |

These are emulated flips at 60 display ticks per second in Edge. Browser wall time and physical hardware performance were not measured. The longest gap between successive flips went from three ticks to two on both routes. CPU counts exclude device charges. The 320-wide indexed frame still costs 144128 device cycles.

Both builds replayed their own recordings from the same feedback controllers. With more frequent input sampling the routes differ. Retries went from two on each to zero on the lower path and one on the upper path. Both runs collected all lenses and reached the beacon. The upper run collected all seven crystals. The motion constants and level geometry stayed fixed.

## What changed

- Clip sprites once before the pixel loop. Copy opaque tiles and label interiors in words with unaligned destination support. Unroll the wrapped background copy. The build checks the assumed opaque areas.
- Clear victory and the previous pickup effect on checkpoint retry. The browser now accepts horizontal stick movement and skips redundant paints. The shared emulator is untouched.
- Both starting positions delivered 600 pictures in 600 ticks, previously 300. In these stationary tests, indexed frame and palette fingerprints plus all 12 telemetry fields matched at each of the 600 corresponding samples across the two scenes. A separate native C comparison found byte-identical indexed buffers in 2048 staged views including odd camera offsets. This is not a claim of identical moving replays.

## Reproduction

From the demo directory with Python, Playwright and Edge installed, run the following commands.

```
python test_player.py
python test.py
python test_upper.py
python benchmark.py . starts.json
python benchmark.py . lower-results.json route.json
python benchmark.py . upper-results.json upper.json
```

The route benchmark also checks Select after winning. Output contains flip ticks and submission rows with area, display tick, CPU cycles since prior submission, a 32-bit indexed frame and palette fingerprint, then the 12 guest telemetry fields in sea.c. The controller test uses a simulated standard gamepad.

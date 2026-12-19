# Tidebreak · Renderer measurements

The guest now skips covered sky, water and sun reflections. It reuses water runs until a new group of columns becomes visible. Exact reciprocal and texture-step tables remove most integer divides. No changes to the emulator, hardware timing, map, art, audio or display resolution.

## Timed benchmark in Edge

Fresh pictures per emulated second with normal guest timing and equal pad durations. The five sections last 180, 72, 120, 135 and 256 display ticks. The combined rate is total flips divided by 763/60 seconds. The camera stops vary slightly as the guest samples movement at picture boundaries. This is a short workload, not a sustained minimum or a browser wall-clock rate.

| Section | Original | Coverage | + division | + water runs and reflection clipping |
|---|---:|---:|---:|---:|
| Start | 15.00 | 15.67 | 18.33 | 18.67 |
| Approach | 14.17 | 15.00 | 17.50 | 17.50 |
| Close | 14.00 | 14.50 | 17.00 | 17.00 |
| Channel | 15.56 | 17.78 | 20.44 | 21.33 |
| Turn | 18.52 | 20.16 | 22.97 | 23.44 |
| Overall | 16.04 | 17.30 | 19.97 | 20.37 |
| Max measured gap (ticks) | 5 | 5 | 4 | 4 |

## Exact comparisons

The comparison harness supplies a fixed pad and guest timestamp at each simulation step. It captures the indexed frame before conversion to RGB555. All three trials matched the saved pre-change SHA-256 of 64,000 pixel bytes plus all 768 palette bytes and nine guest telemetry words on **775/775** pictures. These words cover X, Y, height, heading, remaining sentries, victory, lift, gate and live sentry mask. This is not an assertion that all RAM matches. The two original routes cover 457 frames and the separate combat and exit route covers 318. The first harness changed buttons at the end of a host tick, causing a one-picture input discrepancy. Its original results were discarded. The replacement selects from the entire pad schedule at the guest frame read and preserves that value over host ticks.

Mean cycles per matching picture on the first two routes, excluding each boot picture. Includes CPU, indexed batches and the 144,128-cycle presentation. Fixed replay time is used for equality only.

| View | Original | Coverage | + division | Final |
|---|---:|---:|---:|---:|
| Start | 1,406,128 | 1,345,669 | 1,158,549 | 1,137,103 |
| Approach | 1,566,556 | 1,483,862 | 1,263,716 | 1,242,225 |
| Close | 1,582,326 | 1,494,360 | 1,277,590 | 1,252,625 |
| Channel | 1,356,944 | 1,240,367 | 1,070,694 | 1,044,173 |
| Turn | 1,179,818 | 1,064,364 | 937,520 | 918,524 |
| Upper deck | 1,675,827 | 1,560,427 | 1,308,861 | 1,280,293 |
| Lift | 1,215,282 | 1,073,707 | 930,502 | 898,023 |
| Mean | 1,396,175 | 1,283,655 | 1,096,669 | 1,071,418 |

The 20 FPS budget is 1,073,850 cycles. The upper deck still needs about 206,443 cycles saved per picture. Divides fell from 5,763 to 23 per picture on average. Further gains will need to come from elsewhere.

## Cost and verification

The deferred wall queue reserves 345,600 bytes in existing guest RAM for 320 rays × ten hits × three descriptors × 36 bytes. The two column arrays, water bounds and count add 2,644 bytes. This is a conservative reservation, not measured peak use. The executable grew from 20,296 to 58,248 bytes, fitting before the same LBA 48 art track. Disc size stayed at 5,740,544 bytes. The five frozen hardware files matched their pre-run hashes. Contract v1 passed 22/22. The normal-clock tour crossed the bridge, rode the lift, destroyed five targets and reached the exit.

Run from within Tidebreak with Python, Playwright and Edge. Keep the precision folder with its reference JSON.

~~~text
python compare.py "Play Tidebreak.html" local-check
python compare.py "Play Tidebreak.html" exit-local-check
python bench.py "Play Tidebreak.html" local-fps
python tour.py
~~~

The control was the opaque-strip renderer before coverage clipping. Its fixed replay hashes are included. Names beginning with exit- select the combat route. Benchmark JSON rows contain FPS, largest recorded gap within the section, X, Y, height and heading.

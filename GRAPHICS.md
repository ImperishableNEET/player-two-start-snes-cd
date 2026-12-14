# SNES-CD texture benchmark

Run `node benchmark-graphics.cjs` from the project directory. Add `--json` to record the results, including modeled raster cycles, R3000 cycles, descriptor bytes and host timings. The script boots a tiny MIPS I program in the emulator. It submits every draw and page flip through the R3000's device registers.

The three scenes use the same 128 × 128 texture, projection and screen dimensions for each of five modes. The texture encodes distinct source addresses in RGB555 so the script can identify each sampled texel. The affine subdivision modes divide the surface in world space and project each new vertex. The reference is computed by inverting that projection at screen pixel centers. It is independent of the emulator's rasterizer.

## Foreshortened plane

The device has 357,950 modeled cycles per display tick. One pass of the plane covers 18,934 output pixels. Across these five draws, coverage differs from the analytic silhouette by one edge pixel. The constant-depth control produces the same framebuffer hash in all five modes.

| Mode | Triangles per pass | Modeled cycles, one pass | Mean texture error in texels | 95th percentile error in texels | Missed ticks with 1 / 2 / 4 passes |
|---|---:|---:|---:|---:|---:|
| Affine | 2 | 196,613 | 29.17 | 52.01 | 0 / 8 / 16 |
| Perspective | 2 | 294,911 | <0.01 | 0 | 0 / 8 / 24 |
| Affine, 2 × 2 | 8 | 183,221 | 9.87 | 17.69 | 0 / 8 / 16 |
| Affine, 4 × 4 | 32 | 193,257 | 2.95 | 5.66 | 0 / 8 / 16 |
| Affine, 8 × 8 | 128 | 205,113 | 0.87 | 2.00 | 0 / 8 / 16 |

Missed ticks count how many display ticks beyond eight are needed for eight complete virtual frames. The added passes repeat the same covered area, texture and draw order as the first pass. Each guest frame submits its work, flips the page and yields. In the clipped scene, two passes fit with 2 × 2 subdivision and exceed one tick for the other modes.

## Applying this to a game

- Use perspective correction for surfaces with strong depth changes when the total draw fits the frame. The benchmark's foreshortened plane uses 82% of a tick in this mode.
- Subdivision can make affine mapping viable for the same geometry. Its draw cost depends on the amount of empty space in each triangle's clipped rectangle, which explains why 2 × 2 subdivision can cost less than the unsubdivided draw. At 8 × 8 each pass submits 7,680 bytes of descriptors versus 120 bytes for two triangles. The core currently charges no separate descriptor transfer cost.
- Measure with the expected visible surface sizes and overdraw. This isolated draw includes guest instructions and modeled clipped bounding-box work. It excludes runtime vertex projection, scene traversal, dynamic data uploads, clears and bus contention. The script preloads projected vertices into guest RAM.
- Host wall times are reported separately for inspection. They vary by machine and include JavaScript execution, which does not determine the emulated clock. These results characterize the current emulator's timing policy. Physical raster and memory timing remain design choices.


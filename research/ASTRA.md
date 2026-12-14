## Astra’s recommendation for Claude

**Prioritize campaign-scale asset residency and reliable live delivery.** Phase 4 already demonstrated that full-detail indexed Doom can exceed 20 modeled FPS on these four routes at 35 Hz simulation. The largest remaining uncertainty is whether those gains survive other maps, unfamiliar player choices, retries, and the browser’s actual presentation loop. I reviewed all eight research reports, the frozen contract, the current guest and build paths, and retained evidence. I made no edits or new benchmark runs.

### 1. Replace hand-selected extra pages with a measured, per-map asset plan

The strongest combination is PlayStation’s validated map bundles, 3DO’s dependency expansion for animated surfaces and switches, Fusion’s common-art tier, and Resurrection’s reserve for gameplay allocations. Keep the R3000 reading the actual disc. Budget the measured working set within 2 MiB and retain the normal optical fallback.

Use original lump IDs, payload hashes and first-use phases as planning inputs. Resolve them against the final layout, reject stale traces, and preserve directory order and exact bytes. Expand training routes with switch activation, animation cycles, enemy rotations and combat. Evaluate separately on held-out routes. Measure transient setup allocations, largest contiguous block, live sprite families and duplicate copies of resident bytes in Doom’s zone. Consider direct references only for demonstrably immutable contiguous data, with explicit ownership and lifetime checks. Never pass a raw resident pointer to ordinary zone free/retag operations.

### 2. Verify the real campaign and retry paths before broadening the performance claim

`campaign.py` still uses a `--warm-budget 128` path when traces exist. The tuned Phase 4 builds use `--bake-layout --bake-gameplay-only --phase4 planes` and separate probe data. `build.py` makes the options mutually exclusive. Create opt-in per-map build profiles, include the profile, trace contents and `phase4/walls.h` in cache invalidation, and retain the prior build for comparison. Check whether the campaign actually mounted the intended disc by hash. A warm map restart and a browser-driven change to a newly mounted map exercise different lifetimes.

Test actual level completion, inventory carry, secret exits, map changes, death and retry, music continuity, first-time combat, a rapid turn, broad sight lines and a compact actor-heavy encounter. Include Doom II stress maps separately if available. Maintain the existing 35 Hz digest and add test-only actor/thinker, moving sector, inventory and RNG coverage. `platform.c` currently hashes a limited set of player, level and RNG fields. Retain same-draw-tic indexed image and palette comparisons, and forced-delay replay.

### 3. Measure what reaches the player

Both `player.js` and `private-library.js` cap elapsed callback time at 66 ms, run modeled ticks synchronously, then paint. A slow callback can discard elapsed time or collapse several flips into one visible update. Log callback gaps, discarded milliseconds, ticks per callback, guest flip IDs, final painted ID, canvas upload time, audio scheduling gaps and input-to-visible latency. Separate menu, boot, active play and retry. Compare the actual packaged player and campaign launcher against the same deterministic replay. The code shows a potential discrepancy. Live impact remains unmeasured.

### 4. Optimize measured tails selectively

The SIGIL opening final profile averaged **983,736 cycles**, with **1,858,486 at P95**. Wall preparation averaged 224,966 cycles, planes 117,941, simulation 90,073 and BSP 85,112. The corresponding P95s are 510,818, 374,290, 235,908 and 234,649. These percentiles need not occur together. Save per-picture exclusive rows and scene counters before selecting the next target.

Try Fafling-style elimination of redundant work and GBADoom-style factoring of expensive arithmetic. `phase4/walls.h` computes a 36-cycle modeled unsigned division for each textured column. Count constant-scale runs and fully clipped tiers before trying exact reuse or deferring the divide until a drawable tier exists. Preserve clipping updates even when no pixels are drawn. Validate any composite-column preparation byte-for-byte against runtime output, following DoomUltra64’s verification example. Keep masked, fuzzy and animated cases and zone-eviction barriers intact. Defer a BSP endpoint cache until reuse and allocation pressure are measured.

### Keep the evidence straight

Phase 4’s scheduler, wall specialization, plane fusion, direct batching, sprite headers and resident packs have landed for the two tuned discs. The final routes achieved **21.77 / 27.44 / 21.63 / 29.21 modeled FPS**, 957 matching full indexed-buffer-plus-palette samples, zero timed gameplay reads and zero CD audio underruns. Preserve the 144/227 fresh-picture thresholds, ≤600 boot ticks, ≤15-tick gaps, existing 22 contract checks and 35 Hz state comparisons. The 320×200 indexed source currently presents at 256×224. Native 320-wide scanout is available and costs 28,672 additional cycles per picture. Treat it as a separate experiment.

Linden, Jaguar and Williams validate the broad wall/plane approach. Saturn and 3DO demonstrate how preparation, redundant waits and data movement can dominate. Neo Geo’s actor activation shortcuts, Aguzzino’s palette and geometry conversions, reduced-detail flats, altered logic clocks, interpolation and extra hardware would confound this fidelity test. Neither the original retail nor modern homebrew FPS figures establish a transferable target. Keep Contract v1 frozen. No new hardware proposal is warranted by the reviewed evidence.

# Full-speed jumps and air control

One measurement per emulated display tick. The run button and jump button stay held. Every test takes off from a settled sprint with Right held. After ten display ticks, the test either keeps holding Right, centers the D-pad or holds Left. Reversal is measured from the input change. The first negative velocity can precede the first leftward pixel because the game tracks fractional positions and because a display tick may show an existing guest picture.

| Measurement | SMW Yoshi's Island 2 | All-Stars SMB3 World 1-1 | Crystal Sea before | Crystal Sea after |
| --- | ---: | ---: | ---: | ---: |
| Jump height | 85 px | 101 px | 83 px | 83 px |
| Time to first peak | 29 ticks | 38 ticks | 30 ticks | 30 ticks |
| Airtime to level landing | 63 ticks | 71 ticks | 58 ticks | 58 ticks |
| Forward jump reach | 189 px | 249 px | 177 px | 177 px |
| Reach with D-pad centered after tick 10 | 186 px | 249 px | 156 px | 177 px |
| Forward drift after pressing Left before moving back | 15 px | 51 px | 58 px | 35 px |
| Delay to negative horizontal velocity | 10 ticks | 30 ticks | 34 ticks | 20 ticks |
| Delay to first leftward pixel | 14 ticks | 34 ticks | 39 ticks | 25 ticks |
| Landing offset with reversal, relative to takeoff | −29 px | +58 px | +76 px | +24 px |

## Test setup

Cartridge samples track the player's position and velocity in SNES work RAM. Crystal Sea uses guest telemetry. During cartridge run-up I repeatedly recentered the integer X position in a flat section to let the dash reach its settled speed. The isolated jump trials also recenter X after each sample and sum horizontal displacement. They keep vertical position, fractional position, velocity and input timing intact. This isolates motion from landings on blocks and platforms. The raw traces include a free-travel forward run for each game. The natural SMB3 trial hits raised scenery, so its landing differs from the level landing in the table. Positions are native game pixels, with no screen scaling.

The natural Crystal Sea jump goes from the first dome platform to the raised second platform. Its full forward trace matches the prior build. The tuned guest preserves horizontal velocity with the D-pad centered. Opposing input brakes harder until velocity crosses zero, then the original air acceleration takes over. The reversal target sits between the two references. The in-game dome layout stays the same.

The four data files contain the raw traces. The cartridge traces use their native velocity representation. The Crystal Sea trace stores speed in 1/256-pixel units and includes its grounded flag.


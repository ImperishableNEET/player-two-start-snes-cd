# Running and jumping comparison

Frame-stepped on the local SNES core in Super Mario World’s Yoshi’s Island 2 and Super Mario All-Stars SMB3 World 1-1. Crystal Sea was measured on the flat platform at the start of the dome. Reference positions came from SNES work RAM and Crystal Sea positions from guest telemetry. Distances use integer game-coordinate pixels. Timing uses emulated display ticks.

| Measurement | SMW | All-Stars SMB3 | Crystal Sea before | Crystal Sea after |
| --- | ---: | ---: | ---: | ---: |
| Run travel at tick 12 | 6 px | 3 px | 12 px | 8 px |
| Run travel at tick 24 | 25 px | 14 px | 45 px | 31 px |
| Mean speed during ticks 13–24 | 1.58 px/tick | 0.92 px/tick | 2.75 px/tick | 1.92 px/tick |
| Skid after reversing at tick 22 | 8 px | 6 px | 13 px | 7 px |
| Ticks after reversal to first leftward pixel | 9 | 15 | 10 | 10 |
| Coast travel in first 24 ticks after release | 32 px | 18 px | 23 px | 25 px |
| Standing tap jump height / airtime | 33 px / 28 | 21 px / 24 | 13 px / 18 | 19 px / 24 |
| Standing held jump height / airtime | 64 px / 54 | 71 px / 55 | 55 px / 48 | 64 px / 50 |

The run starts at rest with Right and the dash button held. The skid test reverses direction after 22 ticks and retains dash. The coast test releases both buttons at the same point. The jump tests start from rest. The reference tap is one display tick, and the Crystal Sea tap is two ticks so the guest samples it once. Airtime is measured from the input through the first tick back at the starting height. Integer rounding and the guest’s presentation cadence affect the first visible change. These are run-up measurements on flat ground.

Crystal Sea’s acceleration on the ground is lower, and releasing the controls preserves more momentum. Its short hop is close to SMB3’s height and airtime. Its held jump reaches SMW’s measured height. I reduced the speed bonus to takeoff to preserve the range of full-speed jumps on the existing dome platforms. Full-speed timing stays a little quicker than either reference’s measured run-up.

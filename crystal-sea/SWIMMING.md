# Swimming comparison

Measured in Edge using the bundled SNES core for the two cartridges and the Crystal Sea guest for the demo. One row per emulated display tick. Heights use native game-coordinate pixels, without stretching them to the same output width.

| Build | Rise from one neutral stroke | First tick at peak | Descent over next 15 ticks | First leftward pixel after reversal | Rightward travel before reversal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Super Mario World, Donut Secret 1 | 38 px | 45 | 2 px | 8 ticks | 10 px |
| All-Stars SMB3, World 3-1 | 31 px | 30 | 3 px | 19 ticks | 3 px |
| Crystal Sea before | 35 px | 29 | 5 px | 11 ticks | 26 px |
| Crystal Sea after | 35 px | 29 | 3 px | 7 ticks | 17 px |

## Method

For each game I restored the same underwater starting point before running the neutral stroke, held stroke and turn inputs. The direction test holds Right for 24 display ticks, then holds Left. The reversal measurement uses the first visible change in the integer X coordinate. These are observed response times from those starting points, including input sampling and integer rounding.

For SMW, a temporary in-memory level selection loaded Donut Secret 1. The player swam a little right of the entrance before the capture to clear the pipe. The stroke exhibited five pixels of sideways drift, so the height is an observed gameplay sample. For SMB3, a temporary world selection opened World 3. I entered 3-1, then placed normal Mario in open water and zeroed his velocities for repeatability. SMW and SMB3 positions came from SNES work RAM. Crystal Sea positions came from its existing guest telemetry. The shortest reliable Crystal Sea button tap was held across four display ticks so the guest would sample it once.

A tap and a continuous hold produced the same trajectory in all three tests. The descent window begins at the apex, before the bottom limits the comparison. It describes how quickly the character starts sinking after a stroke.

## Tuning

The main differences were faster early descent and more horizontal travel in Crystal Sea. Its neutral stroke height was already between the two references. The adjustment changes downward acceleration in the guest from 17 to 11 fixed-point units per tick and normal horizontal top speed from 410 to 224. It keeps the faster swim button, existing up/down stroke strengths and current behavior as separate parts of the level. The updated reversal is close to SMW, whose faster turn was the better fit for the reef passages. The stage, editable sprites and frozen console contract need no changes.

[SMB3 WRAM map](https://hericium1.github.io/ram.html) · [SMW disassembly](https://github.com/IsoFrieze/SMWDisX)

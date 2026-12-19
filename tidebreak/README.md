# TIDEBREAK  /  Offshore Division

[Play online](https://imperishableneet.github.io/player-two-start-snes-cd/tidebreak.html) or open [Tidebreak.html](https://github.com/ImperishableNEET/player-two-start-snes-cd/releases/download/v0.3.0/Tidebreak.html) offline and click Start + Audio. The same guest and stereo score are in Tidebreak.ptscd for the current Player Two Start SNES-CD.

Destroy five hovering sentries and pass the eastern floodgate. The radar turns with you. Hold fire for slower aiming and vertical aim assist. The reticle turns red on lock. These are practice targets. They do not shoot back.

W/S or up/down move. Q/R or left/right turn. A/D strafe. F, Z or Ctrl fires. E or Space jumps. Click the view for mouse capture. Move horizontally to turn, left-click to fire, right-click to jump and press Esc to release. Enter after the exit replays. On a standard pad use the D-pad, shoulders, bottom face to fire and right face to jump.

Try strafing left from the start until you line up with the gold stairs. Walk east to the top, turn right, cross the channel, turn left and ride the blue piston. Or take the water route under the crossing.

## Design

Sluice of Life and Ion Maze Foundry inspired the upper and lower routes, Hangar 2600 the compact landmark-driven layout, and SNES-CD Doom the batched indexed walls and spans. All map data, graphics and score are original. This is a fixed-point grid raycaster with one solid vertical interval per cell, not a Build Engine port. Water reflections use inverted wall columns and a distorted sky strip. Upper surfaces approximate texture perspective. Sentries are masked billboards clipped against projected bands. The browser supplies input, audio and display. The MIPS guest draws the scene, HUD and weapon at 320 by 200 and submits it for 320 by 224 display.

## Build from the repository root

Install Python 3.11, NumPy, Pillow and Zig 0.13.0. Put zig on PATH or set ZIG to the executable path.

~~~sh
python -m pip install numpy pillow
python tidebreak/forge.py
~~~

The builder generates the textures, pixel lettering, stereo score, effects and projection tables, compiles the guest and writes Tidebreak.ptscd and Play Tidebreak.html under tidebreak/. The release calls the latter Tidebreak.html. No external games, fonts or music files are needed.

## Test and record

With Microsoft Edge and the Python playwright package installed, run python tidebreak/check.py for a keyboard and audio smoke test or python tidebreak/tour.py for the crossing, lift and exit checks. The tour reads guest telemetry at 0x1e0000. Run python tidebreak/record.py with FFmpeg on PATH to capture two scripted passes. It holds each guest frame for its emulated duration and mixes the score with timestamped sound effects. The video cuts from the lift to a fresh run through the channel.

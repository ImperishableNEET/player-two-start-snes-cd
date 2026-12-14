# Snes9x cartridge core

The two binary distribution files come from [snes9x-wasm v0.3.1](https://github.com/wasm-gaming/snes9x-wasm/releases/tag/v0.3.1), commit 3ceceaa1d8dde676d8ab02179ee56489341672f1. This [build script](https://github.com/wasm-gaming/snes9x-wasm/blob/3ceceaa1d8dde676d8ab02179ee56489341672f1/scripts/build-snes9x.sh) builds the [flat C adapter](https://github.com/wasm-gaming/snes9x-wasm/blob/3ceceaa1d8dde676d8ab02179ee56489341672f1/scripts/shim/s9x_shim.cpp) against [Snes9x commit b5cc765](https://github.com/snes9xgit/snes9x/tree/b5cc7651f9fc02189cb51b5a43848877db5aec42). The project uses the upstream binaries unchanged.

| File | SHA-256 |
| --- | --- |
| snes9x.js | db57362940eadabe94e175df29ba282d6e9c12d7155ec8c3b972f53eae3c8a63 |
| snes9x.wasm | 9049ee5654840616b80ccd2b36ce230098acff511b7e706177c694de754ed4d9 |

The accompanying LICENSE applies to the Snes9x core and limits use to personal, noncommercial purposes. Its notices also appear in every generated HTML build. The PTS-CD accelerator runs through the project's separate disc emulation path.

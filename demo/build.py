"""Build Claude's original scene demo and a self-contained browser player."""
import argparse
import base64
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(KIT))
from bridge_rom import supervisor_rom
from snes_build import snes_script


def page(disc, output):
    licenses = "\n".join((KIT / name).read_text(encoding="utf-8")
                         for name in ("LICENSE-FS32", "LICENSE-N32"))
    parts = ["/*\n" + licenses.replace("*/", "* /") + "\n*/", snes_script()]
    parts.extend((KIT / f"{name}.js").read_text(encoding="utf-8") for name in
                 ("cpu", "r3000", "r3000-bus", "cd-audio", "machine", "pts2-host", "sample-voice"))
    parts.append((KIT / "doom-check/player-audio.js").read_text(encoding="utf-8"))
    parts.append(f'const demoDisc="{base64.b64encode(disc.read_bytes()).decode()}";')
    parts.append((HERE / "player.js").read_text(encoding="utf-8"))
    template = (HERE / "screen.html").read_text(encoding="utf-8")
    title = KIT / "docs" / "claude-demo-title.png"
    poster = base64.b64encode(title.read_bytes()).decode()
    output.write_text(template.replace("TITLE_IMAGE_BASE64", poster)
                      .replace("/*scripts*/", "\n".join(parts)), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=KIT / "out" / "demo")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "src/demo.c", out / "demo.c")
    commands = [
        [HERE / "tools/assets.py", out / "assets.h", args.fonts.resolve()],
        [HERE / "tools/music.py", out / "track.pcm"],
        [KIT / "build_r3000.py", out / "demo.c", out / "demo.n32", "--resident"],
    ]
    for command in commands:
        subprocess.run([sys.executable, *command], cwd=KIT, check=True)
    host = out / "supervisor.sfc"
    host.write_bytes(supervisor_rom())
    disc = out / "snes-cd-demo.ptscd"
    subprocess.run([sys.executable, KIT / "sdk.py", "pack", out / "demo.n32", host, disc,
                    "--pts2", "--disc-set", "0x5344", "--resident-boot", "--id", "0x5344",
                    "--title", "SNES-CD Demo", "--track", out / "track.pcm"], cwd=KIT, check=True)
    page(disc, out / "Demo.html")


if __name__ == "__main__":
    main()

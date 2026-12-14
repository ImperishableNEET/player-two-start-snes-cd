"""Embed the pinned Snes9x browser binary and the cartridge adapter."""
import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "snes-vendor"


def snes_script():
    license_text = (VENDOR / "LICENSE").read_text(encoding="utf-8")
    loader = (VENDOR / "snes9x.js").read_text(encoding="utf-8")
    encoded_binary = base64.b64encode((VENDOR / "snes9x.wasm").read_bytes()).decode("ascii")
    adapter = (ROOT / "snes-base.js").read_text(encoding="utf-8")
    return (
        "/*\n" + license_text.replace("*/", "* /") + "\n*/\n" + loader + "\n"
        "function getSnesVendorBytes() {\n"
        "  const encoded = " + json.dumps(encoded_binary) + ";\n"
        "  return Uint8Array.from(atob(encoded), char => char.charCodeAt(0));\n"
        "}\n" + adapter
    )

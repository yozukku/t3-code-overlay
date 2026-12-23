import json
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/Applications/T3 Code (Beta).app")
ASAR = APP / "Contents/Resources/app.asar"
CLIENT = "apps/server/dist/client"
MODS = HERE / "mods"
OUT = HERE / "frontend"
NEXT = HERE / "frontend.next"


def extract(asar, node, base, relative, target):
    target.mkdir(parents=True, exist_ok=True)
    for name, entry in node["files"].items():
        if "/" in name or name in (".", ".."):
            raise SystemExit(f"Unexpected file name: {name}")
        if "files" in entry:
            extract(asar, entry, base, f"{relative}/{name}", target / name)
        elif entry.get("unpacked"):
            shutil.copyfile(Path(f"{ASAR}.unpacked") / relative / name, target / name)
        else:
            asar.seek(base + int(entry["offset"]))
            (target / name).write_bytes(asar.read(entry["size"]))


shutil.rmtree(NEXT, ignore_errors=True)
with ASAR.open("rb") as asar:
    _, header_size, _, json_size = struct.unpack("<4I", asar.read(16))
    node = json.loads(asar.read(json_size))
    for part in CLIENT.split("/"):
        node = node["files"][part]
    extract(asar, node, 8 + header_size, CLIENT, NEXT)

index = NEXT / "index.html"
html = index.read_text(encoding="utf-8")
if html.count("</head>") != 1:
    raise SystemExit("index.html changed, the mods were not added")
mods = sorted(mod.name for mod in MODS.glob("*.js"))
tags = "".join(f'<script src="/mods/{name}"></script>' for name in mods)
index.write_text(html.replace("</head>", f"{tags}</head>"), encoding="utf-8")
(NEXT / "mods").mkdir()
for name in mods:
    shutil.copyfile(MODS / name, NEXT / "mods" / name)

shutil.rmtree(OUT, ignore_errors=True)
NEXT.rename(OUT)
print(f"{len(mods)} mods: {OUT}")

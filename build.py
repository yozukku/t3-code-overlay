import argparse
import filecmp
import hashlib
import json
import os
import plistlib
import re
import secrets
import shutil
import struct
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODS = HERE / "mods"
OUT = HERE / "frontend"
NEXT = HERE / "frontend.next"
CLIENT = "apps/server/dist/client"
SETTINGS = HERE / "settings.json"
TAG_PREFIX = "t3-"
LABEL = "t3-code-overlay"
AGENT = Path.home() / f"Library/LaunchAgents/{LABEL}.plist"
LOG = Path.home() / f"Library/Logs/{LABEL}.log"
DOMAIN = f"gui/{os.getuid()}"
UPDATE_INTERVAL_SECONDS = 6 * 60 * 60


def load_settings():
    return json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}


def save_setting(name, value):
    SETTINGS.write_text(json.dumps({**load_settings(), name: value}, indent=2) + "\n", encoding="utf-8")


def log(message):
    print(time.strftime("%F %T"), message, flush=True)


def git(*arguments, timeout=10):
    environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes"}
    try:
        result = subprocess.run(
            ["git", "-C", str(HERE), *arguments], capture_output=True, text=True, timeout=timeout, env=environment
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def supported_versions(revision="HEAD"):
    nearest = git("describe", "--tags", "--abbrev=0", "--match", f"{TAG_PREFIX}*", revision)
    tags = git("tag", "--list", f"{TAG_PREFIX}*", "--points-at", f"{nearest}^{{commit}}") if nearest else None
    return [tag[len(TAG_PREFIX) :] for tag in (tags or "").split()]


def mods_hash():
    digest = hashlib.sha256()
    for path in [HERE / "overlay.js", *sorted(MODS.glob("*.js*"))]:
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def t3_version(app):
    return plistlib.loads((app / "Contents/Info.plist").read_bytes())["CFBundleShortVersionString"]


def patch_interface(target, patch):
    paths = list(target.glob(patch["file"]))
    if len(paths) != 1:
        return False
    source = paths[0].read_text(encoding="utf-8")
    names = {}
    for pattern in patch["names"]:
        matches = [match.groupdict() for match in re.finditer(pattern, source)]
        if not matches or any(match != matches[0] for match in matches):
            return False
        names.update(matches[0])

    def fill(template):
        return re.sub("«(.+?)»", lambda name: names[name[1]], template)

    source, count = re.subn(patch["find"], lambda _: fill(patch["replace"]), source)
    if count != 1:
        return False
    paths[0].write_text(f"{source}\n{fill(patch['append'])}\n", encoding="utf-8")
    return True


def page_config(app, setup_url=None):
    version = t3_version(app)
    supported = supported_versions()
    tag = f"{TAG_PREFIX}{version}"
    is_released = version not in supported and bool(git("tag", "--list", tag) or git("ls-remote", "--tags", "origin", tag))
    return {
        "version": version,
        "supported": supported,
        "updateAvailable": is_released,
        "modsHash": mods_hash(),
        "setupId": load_settings().get("setupId"),
        "setupUrl": setup_url,
    }


def extract(asar, node, base, unpacked, target):
    target.mkdir(parents=True, exist_ok=True)
    for name, entry in node["files"].items():
        if "/" in name or name in (".", ".."):
            raise ValueError(f"Unexpected file name: {name}")
        if "files" in entry:
            extract(asar, entry, base, unpacked / name, target / name)
        elif entry.get("unpacked"):
            shutil.copyfile(unpacked / name, target / name)
        else:
            asar.seek(base + int(entry["offset"]))
            (target / name).write_bytes(asar.read(entry["size"]))


def app_version(asar_path):
    stat = asar_path.stat()
    return f"{stat.st_mtime_ns}:{stat.st_size}"


def config_script(config):
    return f"window.t3CodeOverlay = {json.dumps(config)};\n"


def add_mods(target):
    added = []
    (target / "mods").mkdir()
    for mod in sorted(MODS.glob("*.js")):
        patch = mod.with_suffix(".patch.json")
        if patch.exists() and not patch_interface(target, json.loads(patch.read_text(encoding="utf-8"))):
            log(f"{mod.stem} does not fit this version of T3 Code and is off")
            continue
        shutil.copyfile(mod, target / "mods" / mod.name)
        added.append(mod.name)
    return added


def replace_changed_files(source, target):
    old_files = {path.relative_to(target) for path in target.rglob("*") if path.is_file()}
    new_files = {path.relative_to(source) for path in source.rglob("*") if path.is_file()}
    for name in new_files:
        if name not in old_files or not filecmp.cmp(source / name, target / name, shallow=False):
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            os.replace(source / name, target / name)
    for name in old_files - new_files:
        (target / name).unlink()
    shutil.rmtree(source)


def build(app, asar_path, setup_url=None, reload_window=True):
    version = app_version(asar_path)
    shutil.rmtree(NEXT, ignore_errors=True)
    with asar_path.open("rb") as asar:
        _, header_size, _, json_size = struct.unpack("<4I", asar.read(16))
        node = json.loads(asar.read(json_size))
        for part in CLIENT.split("/"):
            node = node["files"][part]
        extract(asar, node, 8 + header_size, Path(f"{asar_path}.unpacked") / CLIENT, NEXT)

    index = NEXT / "index.html"
    html = index.read_text(encoding="utf-8")
    if html.count("</head>") != 1:
        raise ValueError("index.html changed, the mods were not added")
    tags = '<script src="/config.js"></script><script src="/overlay.js"></script>'
    index.write_text(html.replace("</head>", f"{tags}</head>"), encoding="utf-8")
    config = {**page_config(app, setup_url), "mods": add_mods(NEXT)}
    (NEXT / "config.js").write_text(config_script(config), encoding="utf-8")
    shutil.copyfile(HERE / "overlay.js", NEXT / "overlay.js")
    if app_version(asar_path) != version:
        raise ValueError("T3 Code changed during the build")
    (NEXT / ".app-version").write_text(version, encoding="utf-8")

    if reload_window or not is_current(asar_path):
        shutil.rmtree(OUT, ignore_errors=True)
        NEXT.rename(OUT)
    else:
        replace_changed_files(NEXT, OUT)
    return config


def is_current(asar_path):
    marker = OUT / ".app-version"
    return marker.exists() and marker.read_text(encoding="utf-8") == app_version(asar_path)


def is_config_current(app):
    script = (OUT / "config.js").read_text(encoding="utf-8")
    saved = json.loads(script[script.index("{") : script.rindex("}") + 1])
    return all(saved.get(name) == value for name, value in page_config(app).items())


def pull_new_version(app):
    if git("branch", "--show-current") != "main" or git("status", "--porcelain") != "":
        return False
    if git("fetch", "--tags", "origin", "main", timeout=60) is None:
        return False
    version = t3_version(app)
    if version in supported_versions() and version not in supported_versions("FETCH_HEAD"):
        return False
    before = git("rev-parse", "HEAD")
    git("merge", "--ff-only", "FETCH_HEAD")
    return git("rev-parse", "HEAD") != before


def update_in_background(app, asar_path):
    for _ in range(12):
        try:
            if pull_new_version(app):
                log(f"downloaded {git('rev-parse', '--short', 'HEAD')}")
                os.execv(sys.executable, [sys.executable, *sys.argv])
            if not is_current(asar_path):
                log(f"rebuilt for T3 Code {build(app, asar_path)['version']}")
                return
            if not is_config_current(app):
                build(app, asar_path, reload_window=False)
                log("updated the mods")
            return
        except (OSError, ValueError, KeyError, struct.error) as error:
            log(repr(error))
            time.sleep(5)


class SetupServer(HTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1", 0), SetupHandler)
        self.path = f"/{secrets.token_urlsafe(24)}"
        self.url = f"http://127.0.0.1:{self.server_port}{self.path}"
        self.auto_update = None

    def wait_for_answer(self):
        while self.auto_update is None:
            self.handle_request()
        return self.auto_update


class SetupHandler(BaseHTTPRequestHandler):
    def reply(self, status):
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_OPTIONS(self):
        self.reply(200)

    def do_GET(self):
        self.reply(200 if self.path == self.server.path else 404)

    def do_POST(self):
        if self.path != self.server.path:
            self.reply(404)
            return
        answer = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["autoUpdate"]
        self.reply(200)
        self.server.auto_update = answer is True

    def log_message(self, *_):
        pass


def background_python():
    has_system_python = subprocess.run(["xcode-select", "-p"], capture_output=True).returncode == 0
    return "/usr/bin/python3" if has_system_python else shutil.which("python3")


def disable_auto_update():
    subprocess.run(["launchctl", "bootout", f"{DOMAIN}/{LABEL}"], capture_output=True)
    AGENT.unlink(missing_ok=True)


def enable_auto_update(app, asar_path):
    disable_auto_update()
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    command = [background_python(), str(HERE / "build.py"), "--background", "--app", str(app)]
    AGENT.write_bytes(
        plistlib.dumps(
            {
                "Label": LABEL,
                "ProgramArguments": command,
                "WatchPaths": [str(asar_path)],
                "RunAtLoad": True,
                "StartInterval": UPDATE_INTERVAL_SECONDS,
                "StandardOutPath": str(LOG),
                "StandardErrorPath": str(LOG),
            }
        )
    )
    for _ in range(10):
        if subprocess.run(["launchctl", "bootstrap", DOMAIN, str(AGENT)], capture_output=True).returncode == 0:
            return
        time.sleep(0.5)
    raise SystemExit("The frontend is ready, but auto-update could not be turned on")


def install(app, asar_path):
    if "setupId" not in load_settings():
        save_setting("setupId", secrets.token_hex(8))
    auto_update = load_settings().get("autoUpdate")
    setup = SetupServer() if auto_update is None and sys.stdin.isatty() else None
    config = build(app, asar_path, setup.url if setup else None)
    print(f"Built T3 Code {config['version']} with {len(config['mods'])} mods:\n{OUT}")
    if setup:
        print("\nIn T3 Code, open View → Use Custom Frontend… and paste this path.")
        print("Then answer the question in the T3 Code window. Waiting…", flush=True)
        try:
            auto_update = setup.wait_for_answer()
        except KeyboardInterrupt:
            raise SystemExit("\nStopped. Run build.py again to choose auto-update.")
        save_setting("autoUpdate", auto_update)
        build(app, asar_path, reload_window=False)
    if auto_update:
        enable_auto_update(app, asar_path)
    else:
        disable_auto_update()
    print(f"Auto-update is {'on' if auto_update else 'off'}")


parser = argparse.ArgumentParser(description="Build the T3 Code frontend with mods")
parser.add_argument("--app", type=Path, default=Path("/Applications/T3 Code (Beta).app"))
parser.add_argument("--setup", action="store_true", help="ask all questions again")
parser.add_argument("--uninstall", action="store_true", help="turn off auto-update and forget the answers")
parser.add_argument("--background", action="store_true", help=argparse.SUPPRESS)
args = parser.parse_args()
app = args.app.resolve()
asar_path = app / "Contents/Resources/app.asar"

if args.setup or args.uninstall:
    SETTINGS.unlink(missing_ok=True)

if args.uninstall:
    disable_auto_update()
    print("Auto-update is off")
elif args.background:
    update_in_background(app, asar_path)
else:
    install(app, asar_path)

#!/usr/bin/env python3
"""
Build the standalone Bible app (native aarch64 app for R36S).

A single binary draws the text itself via SDL2 + stb_truetype; no browser
or other runtime is needed.

Output:
  dist/standalone/Bibel.sh            -> copy to /roms/ports/
  dist/standalone/bibel/              -> the app itself (binary, data, fonts)
  dist/bibel-r36s-standalone.zip      -> unzip in /roms/ports/

Works on Linux, macOS and Windows (x86_64 or arm64) with Python 3.
Zig is downloaded automatically into .cache/zig on the first run.
Run:  python3 tools/build_app.py [VERSION ...] [--no-zip] [--install]

VERSION is one or more IDs from build.VERSIONS (for example "web" or
"kjv web"). With no ID, every translation whose source JSON is present
in .cache/ is included.
This script does NOT download Bible translations: download the JSON files
yourself from getbible.net (or export them from CrossWire SWORD modules)
and save each as .cache/<source>.json first.
"""

import os
import platform
import shutil
import struct
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(DIST, "standalone")
APP = os.path.join(OUT, "bibel")
CACHE = os.path.join(ROOT, ".cache")
NATIVE = os.path.join(ROOT, "native")

sys.path.insert(0, os.path.join(ROOT, "tools"))
import build as bld  # noqa: E402

ZIG_VERSION = "0.17.1"
ZIG_DIR = os.path.join(CACHE, "zig")
TARGET = "aarch64-linux-gnu.2.17"

FONT_SRC = os.path.join(NATIVE, "fonts")
FONTS = [
    "DejaVuSerif.ttf",
    "DejaVuSerif-Bold.ttf",
    "DejaVuSans.ttf",
    "DejaVuSans-Bold.ttf",
]


def run(cmd, **kw):
    print("  $", " ".join(cmd))
    return subprocess.run(cmd, check=True, **kw)


def host_zig_url():
    system = platform.system().lower()
    osname = {"linux": "linux", "darwin": "macos", "windows": "windows"}.get(system)
    if not osname:
        raise SystemExit("Unsupported host operating system: %s" % system)
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64", "x64"):
        arch = "x86_64"
    elif machine in ("arm64", "aarch64"):
        arch = "aarch64"
    else:
        raise SystemExit("Unsupported host architecture: %s" % machine)
    ext = "zip" if osname == "windows" else "tar.xz"
    return "https://ziglang.org/download/%s/zig-%s-%s-%s.%s" % (
        ZIG_VERSION, arch, osname, ZIG_VERSION, ext)


def ensure_zig():
    exe = "zig.exe" if os.name == "nt" else "zig"
    zig = os.path.join(ZIG_DIR, exe)
    if os.path.exists(zig):
        return zig
    os.makedirs(CACHE, exist_ok=True)
    url = host_zig_url()
    archive = os.path.join(CACHE, "zig-download." + ("zip" if url.endswith(".zip") else "tar.xz"))
    print("Fetching zig %s ..." % ZIG_VERSION)
    try:
        urllib.request.urlretrieve(url, archive)
    except Exception as e:
        raise SystemExit("Could not download Zig from %s: %s" % (url, e))
    tmp = os.path.join(CACHE, "zig-extract")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    if archive.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
    else:
        with tarfile.open(archive, "r:xz") as t:
            try:
                t.extractall(tmp, filter="data")
            except TypeError:
                t.extractall(tmp)
    entries = os.listdir(tmp)
    top = os.path.join(tmp, entries[0]) if (
        len(entries) == 1 and os.path.isdir(os.path.join(tmp, entries[0]))) else tmp
    if os.path.isdir(ZIG_DIR):
        shutil.rmtree(ZIG_DIR)
    shutil.move(top, ZIG_DIR)
    shutil.rmtree(tmp, ignore_errors=True)
    os.remove(archive)
    if os.name != "nt":
        os.chmod(zig, 0o755)
    if not os.path.exists(zig):
        raise SystemExit("Zig was not found after extracting %s" % url)
    return zig


def build_dat(versions):
    """Write bible.dat from the cached JSON sources."""
    path = os.path.join(APP, "bible.dat")
    buf = bytearray()
    buf += b"BIBELDAT1\n"
    buf += struct.pack("<I", len(versions))
    total_ch = total_v = 0
    for ver in versions:
        doc = bld.load_source_json(ver["src"])
        books = bld.normalise(doc)
        for s in (ver["tag"], ver["title"], ver["short"]):
            b = s.encode("utf-8")
            buf += struct.pack("<I", len(b)) + b
        buf += struct.pack("<I", len(books))
        for b in books:
            nb = b["name"].encode("utf-8")
            buf += struct.pack("<I", len(nb)) + nb
            buf += struct.pack("<I", len(b["chapters"]))
            for ch in b["chapters"]:
                verses = [(i + 1, t) for i, t in enumerate(ch) if t]
                buf += struct.pack("<I", len(verses))
                for n, t in verses:
                    tb = t.encode("utf-8")
                    buf += struct.pack("<II", n, len(tb)) + tb
                total_ch += 1
                total_v += len(verses)
        print("  %-6s %2d books, %d chapters" % (ver["tag"], len(books),
              sum(len(b["chapters"]) for b in books)))
    with open(path, "wb") as f:
        f.write(buf)
    print("  bible.dat: %d bytes (%d chapters, %d verses)"
          % (len(buf), total_ch, total_v))
    if len(buf) < 1024:
        raise RuntimeError("bible.dat is empty")


def copy_fonts():
    fdir = os.path.join(APP, "fonts")
    os.makedirs(fdir, exist_ok=True)
    for name in FONTS:
        src = os.path.join(FONT_SRC, name)
        if not os.path.exists(src):
            raise RuntimeError("missing font: " + src)
        shutil.copy2(src, os.path.join(fdir, name))
    shutil.copy2(os.path.join(NATIVE, "DejaVu-LICENSE.txt"), fdir)


def compile_binaries(zig):
    stub_a = os.path.join(CACHE, "sdlstub-aarch64")
    os.makedirs(stub_a, exist_ok=True)
    stub_so = os.path.join(stub_a, "libSDL2-2.0.so.0")
    run([zig, "cc", "-target", TARGET, "-shared", "-fPIC",
         "-Wl,-soname,libSDL2-2.0.so.0", "-o", stub_so,
         os.path.join(NATIVE, "sdl_stub.c")])
    link_a = os.path.join(stub_a, "libSDL2.so")
    if os.path.lexists(link_a):
        os.remove(link_a)
    shutil.copy2(stub_so, link_a)

    out_bin = os.path.join(APP, "bibel.aarch64")
    run([zig, "cc", "-target", TARGET, "-O2", "-Wall", "-Wextra", "-s",
         "-I" + NATIVE, "-o", out_bin, os.path.join(NATIVE, "main.c"),
         "-L" + stub_a, "-lSDL2", "-lm"])
    if os.name != "nt":
        os.chmod(out_bin, 0o755)
    print("  bibel.aarch64: %d KB" % (os.path.getsize(out_bin) // 1024))

    if os.name == "nt":
        # The headless test helper uses POSIX APIs, so it is skipped on Windows.
        print("  skipping local self-test and screenshot on Windows")
        return None

    # Host test tool for self-test and screenshots (uses the SDL stub, no SDL install needed)
    test_bin = os.path.join(CACHE, "bibel_test")
    run([zig, "cc", "-O2", "-Wall", "-Wextra", "-I" + NATIVE,
         "-o", test_bin, os.path.join(NATIVE, "main.c"),
         os.path.join(NATIVE, "sdl_stub.c"), "-lm"])
    return test_bin


def write_png(path, w, h, rgb):
    """Write an RGB24 buffer as PNG (without PIL)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def ppm_to_png(ppm, png):
    with open(ppm, "rb") as f:
        data = f.read()
    # parse P6 header
    parts = []
    idx = 0
    while len(parts) < 4:
        while data[idx:idx + 1].isspace():
            idx += 1
        if data[idx:idx + 1] == b"#":
            while data[idx:idx + 1] != b"\n":
                idx += 1
            continue
        start = idx
        while not data[idx:idx + 1].isspace():
            idx += 1
        parts.append(data[start:idx])
    idx += 1
    assert parts[0] == b"P6" and parts[3] == b"255"
    w, h = int(parts[1]), int(parts[2])
    write_png(png, w, h, data[idx:idx + w * h * 3])


def make_screenshot(test_bin):
    ppm = os.path.join(CACHE, "shot.ppm")
    env = dict(os.environ, BIBEL_DIR=APP)
    run([test_bin, "--shot", ppm, "--ver", "0", "--book", "0",
         "--chapter", "0"], env=env)
    shot = os.path.join(APP, "screenshot.png")
    ppm_to_png(ppm, shot)
    print("  screenshot: %d bytes" % os.path.getsize(shot))


def selftest(test_bin):
    state = os.path.join(CACHE, "selftest-state.conf")
    if os.path.exists(state):
        os.remove(state)
    env = dict(os.environ, BIBEL_DIR=APP, BIBEL_STATE=state)
    r = subprocess.run([test_bin, "--selftest"], env=env,
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        raise RuntimeError("selftest failed")
    print("  " + r.stdout.strip())


LAUNCHER = """#!/bin/bash
# Bible – standalone offline Bible app for R36S / PortMaster.
# No browser or other ports required.
XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

[ -f "$controlfolder/control.txt" ] && source "$controlfolder/control.txt"

if [ -n "$directory" ]; then
  GAMEDIR="/$directory/ports/bibel"
else
  GAMEDIR="$(cd "$(dirname "$0")" && pwd)/bibel"
fi
mkdir -p "$GAMEDIR"
cd "$GAMEDIR" || exit 1

# Source device_info/features AFTER cd, so PortMaster's device_info-*.txt
# files do not land in EmulationStation's working directory.
[ -f "$controlfolder/device_info.txt" ] && source "$controlfolder/device_info.txt"
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
if command -v get_controls >/dev/null 2>&1; then get_controls; fi

ARCH="${DEVICE_ARCH:-aarch64}"
if [ ! -x "$GAMEDIR/bibel.$ARCH" ]; then ARCH="aarch64"; fi
BIN="$GAMEDIR/bibel.$ARCH"
[ -n "$ESUDO" ] && $ESUDO chmod +x "$BIN" 2>/dev/null
chmod +x "$BIN" 2>/dev/null

> "$GAMEDIR/log.txt" && exec > >(tee "$GAMEDIR/log.txt") 2>&1

export BIBEL_DIR="$GAMEDIR"
export LD_LIBRARY_PATH="$GAMEDIR/libs.${ARCH}:$LD_LIBRARY_PATH"
export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"

# PortMaster's get_controls() may pick a stale GO-Advance GUID on R36S
# (dArkOS-RE ships newer SDL2 than 2.0.26). Make sure the GUID that
# EmulationStation actually uses is also present in gptokeyb's controller db.
ES_INPUT="$HOME/.config/emulationstation/es_input.cfg"
[ -f "$ES_INPUT" ] || ES_INPUT="/etc/emulationstation/es_input.cfg"
if [ -f "$ES_INPUT" ] && [ -n "$SDL_GAMECONTROLLERCONFIG_FILE" ]; then
  for guid in $(grep -ao 'deviceGUID="[^"]*"' "$ES_INPUT" 2>/dev/null | cut -d'"' -f2); do
    case "$guid" in -1|"") continue;; esac
    if ! grep -q "^$guid," "$SDL_GAMECONTROLLERCONFIG_FILE" 2>/dev/null; then
      grep -m1 "^$guid," "$controlfolder/gamecontrollerdb.txt" >> "$SDL_GAMECONTROLLERCONFIG_FILE" 2>/dev/null
    fi
  done
fi

# GPTOKEYB from control.txt is a command line (possibly with sudo/-sudokill).
# It must be expanded uncommented/unquoted as below.
[ -z "$GPTOKEYB" ] && GPTOKEYB="gptokeyb -k"
$GPTOKEYB "bibel.$ARCH" -c "$GAMEDIR/bibel.gptk" &
GPTOKEYB_PID=$!
sleep 0.2

if command -v pm_platform_helper >/dev/null 2>&1; then
  pm_platform_helper "$BIN"
fi

"$BIN"
RC=$?

if command -v pm_finish >/dev/null 2>&1; then
  pm_finish
else
  if [ -n "$GPTOKEYB_PID" ]; then
    kill -9 "$GPTOKEYB_PID" 2>/dev/null
  fi
  kill -9 $(pidof gptokeyb) 2>/dev/null
  if [ -n "$ESUDO" ]; then
    $ESUDO systemctl restart oga_events 2>/dev/null &
  fi
  printf "\\033c" > /dev/tty0 2>/dev/null
fi
exit $RC
"""

GPTK = """# Bible – gamepad to keyboard (gptokeyb)
# deadzone is a raw axis value (integer), not a float
deadzone = 12000

a = enter
b = esc
x = x
y = y

start = m
back = t

l1 = q
r1 = e
l2 = z
r2 = c

up = up
up = repeat
down = down
down = repeat
left = left
left = repeat
right = right
right = repeat

left_analog_up = up
left_analog_up = repeat
left_analog_down = down
left_analog_down = repeat
left_analog_left = left
left_analog_left = repeat
left_analog_right = right
left_analog_right = repeat
"""

PORT_JSON = """{
  "version": 3,
  "name": "bibel.zip",
  "items": [
    "Bibel.sh",
    "bibel"
  ],
  "items_opt": [],
  "attr": {
    "title": "Bible",
    "porter": [
      "dig"
    ],
    "desc": "Standalone offline Bible app with {count} translation(s). Switch translation with one button – you stay in the same chapter.",
    "desc_md": null,
    "inst": "No extra ports needed. Uses the firmware's libSDL2-2.0.so.0 (present on R36S/dArkOS-RE/ArkOS).",
    "inst_md": null,
    "genres": [
      "other"
    ],
    "image": null,
    "rtr": true,
    "exp": false,
    "runtime": null,
    "reqs": [],
    "arch": [
      "aarch64"
    ]
  }
}
"""

GAMEINFO = """<?xml version="1.0" encoding="UTF-8"?>
<gameList>
  <game>
    <path>./Bibel.sh</path>
    <name>Bible</name>
    <desc>Standalone offline Bible on handheld ({count} translation(s)).</desc>
    <image>./bibel/screenshot.png</image>
    <rating>1.0</rating>
    <releasedate>20260101T000000</releasedate>
    <developer>Public domain</developer>
    <publisher>Public domain</publisher>
    <genre>Other</genre>
  </game>
</gameList>
"""

README_TXT = """Bible – standalone app for R36S
================================

This is a fully standalone app: no browser or other ports are required.
Includes the binary, {count} translation(s) and fonts.

Installation
------------
Unzip the contents into /roms/ports/ on the SD card, giving you:

    /roms/ports/Bibel.sh
    /roms/ports/bibel/bibel.aarch64
    /roms/ports/bibel/bible.dat
    /roms/ports/bibel/fonts/...
    /roms/ports/bibel/bibel.gptk

Then start "Bible" from the Ports menu.

Controls
--------
  D-pad left/right      previous / next chapter
  D-pad up/down         scroll one line (hold to repeat)
  L1 / R1               previous / next page
  Y / X                 next / previous translation (same chapter)
  A                     choose book and chapter
  B                     menu / back
  Select                cycle theme (light, dark, Catppuccin)
  L2 / R2               smaller / larger text
  Start                 menu

In the menu: Books, Chapters, Go to verse, Translation, Theme,
Text size, Help / buttons and Quit. Choose "Help / buttons"
for the full overview on screen.

The program remembers where you were and which translation you used.
"""


def write_meta(versions):
    n = len(versions)
    word = "translation" if n == 1 else "translations"
    def fill(text):
        return text.replace("{count}", str(n)).replace("translation(s)", word)
    port_json = fill(PORT_JSON)
    gameinfo = fill(GAMEINFO)
    if not os.path.exists(os.path.join(APP, "screenshot.png")):
        gameinfo = gameinfo.replace("    <image>./bibel/screenshot.png</image>\n", "")
    readme = fill(README_TXT)
    with open(os.path.join(OUT, "Bibel.sh"), "w", newline="\n") as f:
        f.write(LAUNCHER)
    os.chmod(os.path.join(OUT, "Bibel.sh"), 0o755)
    with open(os.path.join(APP, "bibel.gptk"), "w", newline="\n") as f:
        f.write(GPTK)
    with open(os.path.join(APP, "port.json"), "w", newline="\n") as f:
        f.write(port_json)
    with open(os.path.join(APP, "gameinfo.xml"), "w", newline="\n") as f:
        f.write(gameinfo)
    with open(os.path.join(APP, "README.txt"), "w", newline="\n") as f:
        f.write(readme)


def make_zip():
    zpath = os.path.join(DIST, "bibel-r36s-standalone.zip")
    if os.path.exists(zpath):
        os.remove(zpath)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _dirs, names in os.walk(OUT):
            for n in names:
                full = os.path.join(base, n)
                rel = os.path.relpath(full, OUT)
                if rel.endswith("log.txt") or rel.endswith("state.conf"):
                    continue
                zi = zipfile.ZipInfo(rel)
                zi.external_attr = 0o755 << 16 if rel.endswith(".sh") or \
                    rel.endswith(".aarch64") else 0o644 << 16
                zi.compress_type = zipfile.ZIP_DEFLATED
                with open(full, "rb") as f:
                    z.writestr(zi, f.read())
    print("  zip: %s (%d MB)" % (zpath, os.path.getsize(zpath) // 1048576))
    return zpath


def find_sd_card():
    card = os.environ.get("BIBEL_SD")
    if card:
        return card
    candidates = []
    if sys.platform.startswith("linux"):
        user = os.environ.get("USER") or os.environ.get("LOGNAME")
        if user:
            candidates.append(os.path.join("/run/media", user, "EASYROMS"))
    elif sys.platform == "darwin":
        candidates.append("/Volumes/EASYROMS")
    for cand in candidates:
        if os.path.isdir(os.path.join(cand, "ports")):
            return cand
    return None


def install_to_sd():
    card = find_sd_card()
    if not card:
        print("SD card not found. Copy the zip manually to /roms/ports/, or set "
              "BIBEL_SD to the mounted card path (for example E:\\ on Windows).")
        return False
    ports = os.path.join(card, "ports")
    if not os.path.isdir(ports):
        print("SD card has no ports folder at %s – skipping install." % ports)
        return False
    dst = os.path.join(ports, "bibel")
    # Keep the user's existing reading state and Bible data file.
    preserved = {}
    for name in ("state.conf", "bible.dat"):
        src = os.path.join(dst, name)
        if os.path.exists(src):
            with open(src, "rb") as f:
                preserved[name] = f.read()
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    ignore = ["log.txt", "state.conf"]
    if "bible.dat" in preserved:
        ignore.append("bible.dat")
    shutil.copytree(APP, dst, ignore=shutil.ignore_patterns(*ignore))
    for name, data in preserved.items():
        with open(os.path.join(dst, name), "wb") as f:
            f.write(data)
    shutil.copy2(os.path.join(OUT, "Bibel.sh"),
                 os.path.join(ports, "Bibel.sh"))
    os.chmod(os.path.join(ports, "Bibel.sh"), 0o755)
    subprocess.run(["sync"], check=False)
    print("Installed to SD card: %s" % ports)
    return True


def main():
    opts = [a for a in sys.argv[1:] if a.startswith("-")]
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    if only:
        known = {v["id"] for v in bld.VERSIONS}
        unknown = [a for a in only if a not in known]
        if unknown:
            sys.exit("unknown version ID: %s (available: %s)"
                     % (", ".join(unknown), ", ".join(v["id"] for v in bld.VERSIONS)))
        versions = [v for v in bld.VERSIONS if v["id"] in only]
    else:
        versions = [v for v in bld.VERSIONS
                    if os.path.exists(bld.source_path(v))]
        if not versions:
            sys.exit(
                "No translation source files found in %s\n"
                "Download one or more getbible JSON files yourself from "
                "getbible.net (or export them from CrossWire SWORD modules) "
                "and save each as .cache/<source>.json, then run again.\n"
                "Expected filenames: %s"
                % (bld.CACHE, ", ".join(os.path.basename(bld.source_path(v))
                                        for v in bld.VERSIONS)))
    for ver in versions:
        if not os.path.exists(bld.source_path(ver)):
            sys.exit("Missing translation source JSON: %s\n"
                     "Download it yourself from getbible.net and save it there."
                     % bld.source_path(ver))

    print("Building standalone Bible app ...")
    if os.path.isdir(APP):
        shutil.rmtree(APP)
    os.makedirs(APP, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    build_dat(versions)
    copy_fonts()
    zig = ensure_zig()
    test_bin = compile_binaries(zig)
    if test_bin:
        selftest(test_bin)
        make_screenshot(test_bin)
    write_meta(versions)

    zpath = None
    if "--no-zip" not in opts:
        zpath = make_zip()
    print("\nDone:")
    print("  folder: %s" % OUT)
    if zpath:
        print("  zip:   %s" % zpath)

    if "--install" in opts or os.environ.get("BIBEL_INSTALL") == "1":
        install_to_sd()


if __name__ == "__main__":
    main()

"""Compare Pi PCB's reader of Altium boards with KiCad's importer of the same files.

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/compare_altium.py board.PcbDoc other/folder
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/compare_altium.py --public

Every board is converted once with kicad-cli into build/altium/converted/ and read back; then pads, plated
holes, the routed length of every net on every layer, poured copper and parts are compared. --public first
downloads the boards the reader was written against into build/altium/boards/ (about 60 MB): KiCad's own
test files, ODrive v3, Pixhawk, LimeSDR-Mini and EITWatch. They belong to their authors and stay out of
this repository.

Exit code 1 when a pad, a hole or routed copper that has a net differs. Copper areas are only listed: KiCad
leaves imported planes unfilled until its user fills them, while this reader works their copper out.
Needs an installed KiCad; standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pi_pcb import altium_file, kicad_file, session  # noqa: E402

WORK = ROOT / "build" / "altium"
ENDINGS = (".pcbdoc", ".schdoc", ".prjpcb")
KICAD_TESTS = "https://gitlab.com/api/v4/projects/kicad%2Fcode%2Fkicad/repository"
GITHUB = {
    "odriverobotics/ODriveHardware": ("v3/",),
    "PX4/Hardware": ("FMUv3_REV_D/", "PSMv3_REV_C/", "Pixhawk_debug_adapter/", "IMUv3_REV_C/"),
    "myriadrf/LimeSDR-Mini": ("hardware/1v3/LimeSDR_Mini_1v3.PrjPcb", "hardware/1v3/PCB/LimeSDR_Mini_1v3_Rounded.PcbDoc", "hardware/1v3/S"),
    "XuanyouLiu/EITWatch_Hardware": ("altium/",),
}


# ---- the public boards --------------------------------------------------------------------------

def fetch(url, tries=4):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pi-pcb-build"}), timeout=120) as response:
                return response.read()
        except urllib.error.HTTPError:
            raise
        except OSError:                             # a connection that broke
            if attempt == tries - 1:
                raise
            time.sleep(2 + 2 * attempt)


def keep(target, url):
    if not target.exists():
        data = fetch(url)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print(f"downloaded {target} ({len(data) / 1024:.0f} KB)", flush=True)


def download_public(folder):
    for part in ("qa/data/pcbnew/plugins/altium", "qa/data/eeschema/plugins/altium"):
        page = 1
        while True:
            entries = json.loads(fetch(f"{KICAD_TESTS}/tree?path={urllib.parse.quote(part)}&recursive=true&per_page=100&page={page}"))
            for entry in entries:
                if entry["type"] == "blob" and entry["path"].lower().endswith(ENDINGS):
                    keep(folder / "kicad" / entry["path"].split("/altium/", 1)[1], f"{KICAD_TESTS}/files/{urllib.parse.quote(entry['path'], safe='')}/raw?ref=master")
            if len(entries) < 100:
                break
            page += 1
    for repository, parts in GITHUB.items():
        branch = json.loads(fetch(f"https://api.github.com/repos/{repository}"))["default_branch"]
        for entry in json.loads(fetch(f"https://api.github.com/repos/{repository}/git/trees/{branch}?recursive=1"))["tree"]:
            if entry["type"] == "blob" and entry["path"].lower().endswith(ENDINGS) and entry["path"].startswith(parts):
                keep(folder / repository.split("/")[1] / entry["path"], f"https://raw.githubusercontent.com/{repository}/{branch}/{urllib.parse.quote(entry['path'])}")


# ---- the comparison -----------------------------------------------------------------------------

def without_counterpart(items, others, dx, dy, reach=0.02):
    """The items (x, y, net, name, sizes) that have none of the same net, name and sizes within reach, once moved by dx, dy."""
    cells = {}
    for other in others:
        cells.setdefault((round(other[0]), round(other[1]), *other[2:4]), []).append(other)
    missing = []
    for item in items:
        x, y, sizes = item[0] + dx, item[1] + dy, item[4]
        near = (other for column in {round(x - reach), round(x + reach)} for row in {round(y - reach), round(y + reach)} for other in cells.get((column, row, *item[2:4]), ()))
        if not any(math.hypot(other[0] - x, other[1] - y) <= reach and len(other[4]) == len(sizes) and all(abs(a - b) <= reach for a, b in zip(sizes, other[4])) for other in near):
            missing.append(item)
    return missing


def pads_of(board):
    """An unplated hole counts by its drill alone: KiCad keeps neither its ring nor its number."""
    return [(pad.x, pad.y, pad.net, "", tuple(sorted(pad.drill))) if pad.kind == "np_thru_hole" else
            (pad.x, pad.y, pad.net, pad.number, (*sorted((pad.width, pad.height)), *sorted(pad.drill or ()))) for pad in board.pads]


def holes_of(board):
    """Plated holes, whether drawn as via or pad: KiCad turns the vias inside a component into pads of its footprint."""
    return [(via.x, via.y, via.net, "", (via.drill,)) for via in board.vias] + [(pad.x, pad.y, pad.net, "", (min(pad.drill),)) for pad in board.pads if pad.is_plated_hole]


def lengths_of(board):
    table = Counter()
    for track in board.tracks:
        table[track.net, track.layer] += track.length
    return table


def areas_of(board):
    table = Counter()
    for zone in board.zones:
        for fill in zone.fills:
            if zone.net:
                table[zone.net, fill.layer] += fill.area
    return table


def differences(ours, theirs, absolute, relative):
    return {key: (ours[key], theirs[key]) for key in sorted(set(ours) | set(theirs)) if abs(ours[key] - theirs[key]) > max(absolute, relative * abs(theirs[key]))}


def compare(source, converted):
    """Print how both readers see one board; returns True when pads, holes and routed copper agree."""
    begin = time.perf_counter()
    ours = altium_file.load_board(source)
    seconds = time.perf_counter() - begin
    theirs = kicad_file.load_board(converted)
    dx, dy = (theirs.bounds[index] - ours.bounds[index] for index in (0, 1))    # KiCad centres the board on its sheet
    pads, holes = pads_of(ours), holes_of(ours)
    lost_pads = without_counterpart(pads, pads_of(theirs), dx, dy)
    lost_holes = without_counterpart(holes, holes_of(theirs), dx, dy)
    lengths, their_lengths = lengths_of(ours), lengths_of(theirs)
    routed = differences(lengths, their_lengths, 0.05, 0.0)
    areas, their_areas = areas_of(ours), areas_of(theirs)
    poured = differences(areas, their_areas, 0.5, 0.005)
    parts = {footprint.reference: footprint.side for footprint in theirs.footprints}
    moved = [footprint.reference for footprint in ours.footprints if footprint.reference != "Free" and parts.get(footprint.reference) != footprint.side]
    print(f"{source}\n  read in {seconds:.1f} s; layers {len(ours.copper_layers)} and {len(theirs.copper_layers)}, parts {len(ours.footprints)} and {len(theirs.footprints)}, nets {len(ours.nets)} and {len(theirs.nets)}")
    print(f"  same pads {len(pads) - len(lost_pads)} of {len(pads)}, same holes {len(holes) - len(lost_holes)} of {len(holes)}, routed {sum(lengths.values()):.1f} and {sum(their_lengths.values()):.1f} mm, "
          f"copper areas alike {len(set(areas) | set(their_areas)) - len(poured)} of {len(set(areas) | set(their_areas))}")
    for title, rows in (("pads", lost_pads), ("holes", lost_holes), ("parts", moved)):
        if rows:
            named = [row if isinstance(row, str) else f"{row[2] or 'no net'} {row[3]} at ({row[0]:.2f}, {row[1]:.2f}) {[round(value, 2) for value in row[4]]}" for row in rows[:3]]
            print(f"  {title} without a counterpart: {'; '.join(named)}{' ...' if len(rows) > 3 else ''}")
    for title, rows, unit in (("routed length", routed, "mm"), ("copper", poured, "mm2")):
        for (net, layer), (mine, other) in list(rows.items())[:6]:
            print(f"  {title} of {net or 'no net'} on {layer}: {mine:.1f} and {other:.1f} {unit}")
    return not any(item[2] for item in lost_pads + lost_holes) and not any(net for net, _ in routed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("boards", nargs="*", help=".PcbDoc files, or folders to look for them in")
    parser.add_argument("--public", action="store_true", help="download and compare the public boards")
    args = parser.parse_args(argv)
    places = [Path(name) for name in args.boards]
    if args.public:
        download_public(WORK / "boards")
        places.append(WORK / "boards")
    sources = [path for place in places for path in (sorted(item for item in place.rglob("*") if item.suffix.lower() == ".pcbdoc") if place.is_dir() else [place])]
    if not sources:
        parser.error("name a board or a folder, or add --public")
    alike = True
    for source in sources:
        converted = WORK / "converted" / "-".join(source.resolve().with_suffix(".kicad_pcb").parts[-4:]).replace(" ", "_")
        converted.parent.mkdir(parents=True, exist_ok=True)
        try:
            if not converted.exists():
                session.import_board(source, converted)
            alike = compare(source, converted) and alike
        except (RuntimeError, OSError, kicad_file.BoardReadError) as error:
            print(f"{source}\n  not compared: {error}")
            alike = False
    print("Pads, holes and routed copper agree." if alike else "The two readers differ; see above.")
    return 0 if alike else 1


if __name__ == "__main__":
    raise SystemExit(main())

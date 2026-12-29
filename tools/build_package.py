"""Build the add-on archive that KiCad's Plugin and Content Manager installs.

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/build_package.py              a test build in dist/
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/build_package.py --release    refuses CHANGE-ME placeholders
    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/build_package.py --folder DIR  the unpacked plugin, to copy into
                                                                                       Documents/KiCad/10.0/plugins/ while developing

Writes dist/pi-pcb-<version>-kicad.zip (install it with Plugin and Content Manager > Install from File)
and dist/pi-pcb-<version>-metadata.json, the file with download_url, download_sha256, download_size and
install_size that a merge request to the KiCad metadata repository needs
(https://gitlab.com/kicad/addons/metadata, packages/<identifier>/metadata.json).

Everything comes from packaging/package.json, plugin/, src/pi_pcb and LICENSE. Nothing from sources/
or database/ is packed: the two source collections carry no licence. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sqlite3
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import schema_check  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER = "CHANGE-ME"
STAMP = (2026, 1, 1, 0, 0, 0)               # one date for every entry; see zip_bytes
TEXT = (".py", ".json", ".txt", ".html", ".css", ".js", ".md")


def version():
    return re.search(r'__version__ = "([^"]+)"', (ROOT / "src" / "pi_pcb" / "__init__.py").read_text(encoding="utf-8")).group(1)


def config():
    return json.loads((ROOT / "packaging" / "package.json").read_text(encoding="utf-8"))


def plugin_manifest(settings):
    """plugin.json, read by KiCad's IPC plugin loader (schema https://go.kicad.org/api/schemas/v1).

    An action's "icon" in package.json names its icon set in plugin/icons (pi-pcb when absent).
    """
    actions = []
    for action in settings["actions"]:
        entry = dict(action)
        icon = entry.pop("icon", "pi-pcb")
        entry["icons-light"] = [f"icons/{icon}-light-24.png", f"icons/{icon}-light-48.png"]
        entry["icons-dark"] = [f"icons/{icon}-dark-24.png", f"icons/{icon}-dark-48.png"]
        actions.append(entry)
    return {"$schema": "https://go.kicad.org/api/schemas/v1", "identifier": settings["identifier"], "name": settings["name"],
            "description": settings["description"], "runtime": {"type": "python", "min_version": "3.9"}, "actions": actions}


def package_metadata(settings, number):
    """metadata.json inside the archive (schema https://go.kicad.org/pcm/schemas/v2): no download_* keys here."""
    return {"$schema": "https://go.kicad.org/pcm/schemas/v2", "name": settings["name"], "description": settings["description"],
            "description_full": settings["description_full"], "identifier": settings["identifier"], "type": "plugin",
            "author": settings["author"], "license": settings["license"], "resources": settings["resources"], "tags": settings["tags"],
            "versions": [{"version": number, "status": settings["status"], "kicad_version": settings["kicad_version"], "runtime": "ipc"}]}


def dumped(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def content(path):
    """A file as it goes into the archive: texts with LF line ends, whatever the checkout made of them."""
    data = path.read_bytes()
    return data.replace(b"\r\n", b"\n") if path.suffix in TEXT or path.name == "LICENSE" else data


def plugin_files(settings):
    """{path inside plugins/: bytes}"""
    files = {"plugin.json": dumped(plugin_manifest(settings)),
             "requirements.txt": ("\n".join(settings["requirements"]) + "\n").encode("utf-8"),
             "LICENSE": content(ROOT / "LICENSE")}
    for path in sorted((ROOT / "plugin").rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            files[path.relative_to(ROOT / "plugin").as_posix()] = content(path)
    source = ROOT / "src" / "pi_pcb"
    for path in sorted(source.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            files["pi_pcb/" + path.relative_to(source).as_posix()] = content(path)
    return files


def archive_files(settings, number):
    files = {"metadata.json": dumped(package_metadata(settings, number)), "resources/icon.png": (ROOT / "packaging" / "icon.png").read_bytes()}
    files.update({"plugins/" + name: data for name, data in plugin_files(settings).items()})
    return files


# ---- checks ---------------------------------------------------------------------------------------

def _png_size(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def quoted_sentences(files, length=12):
    """Runs of `length` words that the archive shares with the source collections, from the local library when it was built."""
    library = ROOT / "database" / "pcb_knowledge.sqlite"
    if not library.exists():
        return None
    shingles = {}
    for name, data in files.items():
        if name.endswith(TEXT):
            words = _words(data.decode("utf-8", errors="replace"))
            for index in range(len(words) - length + 1):
                shingles.setdefault(" ".join(words[index:index + length]), name)
    found = {}
    connection = sqlite3.connect(f"file:{library.as_posix()}?mode=ro", uri=True)
    try:
        texts = connection.execute("SELECT id, body_plain FROM rule UNION ALL SELECT id, risk || ' ' || reason || ' ' || challenge || ' ' || acceptance FROM failure_case "
                                   "UNION ALL SELECT id, use_when || ' ' || inputs || ' ' || output FROM guide").fetchall()
    finally:
        connection.close()
    for identifier, text in texts:
        words = _words(text)
        for index in range(len(words) - length + 1):
            run = " ".join(words[index:index + length])
            if run in shingles:
                found.setdefault(shingles[run], set()).add(identifier)
    return found


def problems(settings, files, release):
    """Everything that would make KiCad or the metadata repository refuse the package."""
    found = []
    manifest = json.loads(files["plugins/plugin.json"])
    metadata = json.loads(files["metadata.json"])
    for data, name, label in ((manifest, "api.v1.schema.json", "plugin.json"), (metadata, "pcm.v2.schema.json", "metadata.json")):
        schema = schema_check.kicad_schema(name)
        if schema is None:
            print(f"note: KiCad's {name} was not found; {label} was not checked against it", file=sys.stderr)
            continue
        found += [f"{label} {line}" for line in schema_check.errors(data, schema)]
    if len(settings["description"]) > 150:
        found.append(f"description has {len(settings['description'])} characters; the package guide allows 150")
    for action in manifest["actions"]:
        if f"plugins/{action['entrypoint']}" not in files:
            found.append(f"action {action['identifier']}: {action['entrypoint']} is not in the package")
        for icon in action["icons-light"] + action["icons-dark"]:
            size = _png_size(files.get(f"plugins/{icon}", b""))
            wanted = int(re.search(r"(\d+)\.png$", icon).group(1))
            if size != (wanted, wanted):
                found.append(f"icon {icon} is {size}, should be {wanted} x {wanted}")
    if _png_size(files["resources/icon.png"]) != (64, 64):
        found.append("resources/icon.png must be 64 x 64 pixels")
    for name in files:
        if name.split("/")[0] not in ("plugins", "resources", "metadata.json") or re.search(r"(^|/)(sources|database|build|dist)/|\.sqlite$|\.pyc$", name):
            found.append(f"{name} does not belong in the package")
    if release and any(PLACEHOLDER in json.dumps(data) for data in (manifest, metadata, settings["download_url"])):
        found.append(f"{PLACEHOLDER} is still in packaging/package.json; put your GitHub name there")
    quotes = quoted_sentences(files)
    if quotes is None:
        print("note: the local library is not built, so the package was not compared with the source collections' text", file=sys.stderr)
    else:
        found += [f"{name} repeats text of the source collections ({', '.join(sorted(ids)[:5])})" for name, ids in quotes.items()]
    return found


# ---- output ---------------------------------------------------------------------------------------

def zip_bytes(files):
    """A zip file that comes out the same, byte for byte, on every computer: anybody can rebuild a release and compare
    its SHA-256. Compression would depend on the zlib of the computer, so the files are only stored."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as archive:
        for name in sorted(files):
            entry = zipfile.ZipInfo(name, STAMP)
            entry.create_system = 3                     # Python would write down the present system
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, files[name])
    return buffer.getvalue()


def write_archive(files, target):
    data = zip_bytes(files)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return data


def write_folder(files, folder, force):
    folder = Path(folder)
    if folder.exists() and any(folder.iterdir()):
        if not force:
            raise SystemExit(f"{folder} is not empty; add --force to replace the files of the plugin in it")
    for name, data in files.items():
        if name.startswith("plugins/"):
            target = folder / name[len("plugins/"):]
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return folder


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--release", action="store_true", help="refuse placeholders")
    parser.add_argument("--folder", help="write the unpacked plugin folder here instead of an archive")
    parser.add_argument("--force", action="store_true", help="with --folder: write into a folder that is not empty")
    parser.add_argument("--output", default=str(ROOT / "dist"), help="folder for the archive (default dist/)")
    args = parser.parse_args(argv)

    settings, number = config(), version()
    files = archive_files(settings, number)
    found = problems(settings, files, args.release)
    if found:
        print("The package is not ready:", *found, sep="\n  ", file=sys.stderr)
        return 1
    if args.folder:
        print(f"wrote {write_folder(files, args.folder, args.force)}")
        return 0
    name = f"pi-pcb-{number}-kicad.zip"
    archive = write_archive(files, Path(args.output) / name)
    entry = dict(package_metadata(settings, number)["versions"][0])
    entry.update(download_url=settings["download_url"].format(version=number, archive=name), download_sha256=hashlib.sha256(archive).hexdigest(),
                 download_size=len(archive), install_size=sum(len(data) for data in files.values()))      # KiCad's validator adds up every file of the zip
    repository = package_metadata(settings, number)
    repository["versions"] = [entry]
    repository_path = Path(args.output) / f"pi-pcb-{number}-metadata.json"
    repository_path.write_bytes(dumped(repository))
    print(f"wrote {Path(args.output) / name} ({len(archive) / 1024:.0f} KB, {len(files)} files, sha256 {entry['download_sha256']})")
    print(f"wrote {repository_path}")
    if args.release:
        submission = Path(args.output) / "kicad-metadata" / "packages" / settings["identifier"]
        submission.mkdir(parents=True, exist_ok=True)
        (submission / "metadata.json").write_bytes(dumped(repository))
        (submission / "icon.png").write_bytes((ROOT / "packaging" / "icon.png").read_bytes())
        print(f"wrote {submission}, the folder a merge request to the KiCad metadata repository adds (docs/kicad-submission.md)")
    if PLACEHOLDER in json.dumps(repository):
        print(f"note: test build; {PLACEHOLDER} placeholders remain in packaging/package.json", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

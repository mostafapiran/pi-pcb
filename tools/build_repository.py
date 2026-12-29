"""Write Pi PCB's own repository for KiCad's Plugin and Content Manager.

    "C:/Program Files/KiCad/10.0/bin/python.exe" tools/build_repository.py --verify

KiCad's official list of add-ons is kept on gitlab.com. Where that cannot be used, KiCad still installs
and updates the plugin from a repository of its own, added once under
Plugin and Content Manager > Manage... with the address that this script prints. The files go to pcm/
and are served from GitHub:

    pcm/repository.json   read first by KiCad: names the other two files and their SHA-256
    pcm/packages.json     every published version: download address, SHA-256 and sizes
    pcm/resources.zip     <identifier>/icon.png, the icon shown in the list

Run it after `tools/build_package.py --release`, once the archive is attached to the GitHub release:
it adds dist/pi-pcb-<version>-metadata.json to the versions already in pcm/packages.json. --verify
also downloads every version and compares it with its SHA-256 and size. Standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_package  # noqa: E402
import schema_check  # noqa: E402

ROOT = build_package.ROOT
REPOSITORY_SCHEMA = "https://go.kicad.org/pcm/schemas/v1#/definitions/Repository"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def version_key(entry):
    return tuple(int(part) for part in entry["version"].split("."))


def merged_packages(existing, metadata):
    """packages.json: the package as `metadata` describes it, with its versions added to those already published."""
    versions = {}
    for package in (existing or {}).get("packages", []):
        if package.get("identifier") == metadata["identifier"]:
            for entry in package.get("versions", []):
                versions[entry["version"]] = entry
    for entry in metadata["versions"]:
        versions[entry["version"]] = entry
    package = dict(metadata)
    package["versions"] = sorted(versions.values(), key=version_key)
    return {"packages": [package]}


def resources_archive(identifier, icon):
    """resources.zip with the one icon, written the same way every time."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        entry = zipfile.ZipInfo(f"{identifier}/icon.png", build_package.STAMP)
        entry.compress_type = zipfile.ZIP_DEFLATED
        entry.external_attr = 0o644 << 16
        archive.writestr(entry, icon)
    return buffer.getvalue()


def resource_entry(base_url, name, data, previous, now):
    """A file named in repository.json. The SHA-256 in the address makes caches fetch a changed file anew,
    as KiCad's own repository does; the time stays the same while the file does."""
    digest = sha256(data)
    stamp = previous["update_timestamp"] if previous and previous.get("sha256") == digest else int(now)
    return {"url": f"{base_url}{name}?sha256={digest}", "sha256": digest, "update_timestamp": stamp,
            "update_time_utc": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(stamp))}


def build(metadata, icon, output, base_url, maintainer, now=None):
    """Write packages.json, resources.zip and repository.json into output; returns the repository."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    now = time.time() if now is None else now
    previous = read_json(output / "repository.json") or {}
    packages = build_package.dumped(merged_packages(read_json(output / "packages.json"), metadata))
    resources = resources_archive(metadata["identifier"], icon)
    repository = {"$schema": REPOSITORY_SCHEMA, "name": "Pi PCB repository", "maintainer": maintainer,
                  "packages": resource_entry(base_url, "packages.json", packages, previous.get("packages"), now),
                  "resources": resource_entry(base_url, "resources.zip", resources, previous.get("resources"), now)}
    (output / "packages.json").write_bytes(packages)
    (output / "resources.zip").write_bytes(resources)
    (output / "repository.json").write_bytes(build_package.dumped(repository))
    return repository


def problems(output):
    """Everything that would make KiCad refuse the repository."""
    output = Path(output)
    found = []
    repository = read_json(output / "repository.json")
    files = {"packages": (output / "packages.json").read_bytes(), "resources": (output / "resources.zip").read_bytes()}
    for key, data in files.items():
        if repository[key]["sha256"] != sha256(data):
            found.append(f"repository.json: the SHA-256 given for {key} is not that of the file")
    packages = json.loads(files["packages"])
    for name in ("pcm.v1.schema.json", "pcm.v2.schema.json"):
        schema = schema_check.kicad_schema(name)
        if schema is None:
            print(f"note: KiCad's {name} was not found; the repository was not checked against it", file=sys.stderr)
            continue
        for value, definition, label in ((repository, "Repository", "repository.json"), (packages, "PackageArray", "packages.json")):
            target = dict(schema, **{"$ref": f"#/definitions/{definition}"})
            found += [f"{label} ({name}) {line}" for line in schema_check.errors(value, target)]
    with zipfile.ZipFile(io.BytesIO(files["resources"])) as archive:
        icons = set(archive.namelist())
    for package in packages["packages"]:
        if f"{package['identifier']}/icon.png" not in icons:
            found.append(f"resources.zip has no icon for {package['identifier']}")
        for entry in package["versions"]:
            missing = [key for key in ("download_url", "download_sha256", "download_size", "install_size") if key not in entry]
            if missing:
                found.append(f"packages.json: version {entry['version']} has no {', '.join(missing)}")
    return found


def download_problems(packages):
    """Downloads every version and compares it with the SHA-256 and size that packages.json gives."""
    found = []
    for package in packages["packages"]:
        for entry in package["versions"]:
            request = urllib.request.Request(entry["download_url"], headers={"User-Agent": "pi-pcb-build"})
            try:
                with urllib.request.urlopen(request, timeout=120) as response:
                    data = response.read()
            except (urllib.error.URLError, OSError) as error:
                found.append(f"{entry['download_url']}: {error}")
                continue
            if sha256(data) != entry["download_sha256"] or len(data) != entry["download_size"]:
                found.append(f"{entry['download_url']}: the download differs from its SHA-256 or size")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--metadata", help="release metadata to add (default dist/pi-pcb-<version>-metadata.json)")
    parser.add_argument("--output", default=str(ROOT / "pcm"), help="folder of the repository files (default pcm/)")
    parser.add_argument("--verify", action="store_true", help="also download every version and compare it with its SHA-256 and size")
    args = parser.parse_args(argv)

    settings = build_package.config()
    metadata_path = Path(args.metadata) if args.metadata else ROOT / "dist" / f"pi-pcb-{build_package.version()}-metadata.json"
    if not metadata_path.exists():
        print(f"{metadata_path} is missing; run tools/build_package.py --release first", file=sys.stderr)
        return 1
    metadata = read_json(metadata_path)
    if build_package.PLACEHOLDER in json.dumps(metadata):
        print(f"{metadata_path} still has {build_package.PLACEHOLDER} placeholders; build it with --release", file=sys.stderr)
        return 1
    base_url = settings["pcm_repository_url"]
    maintainer = {"name": settings["author"]["name"], "contact": settings["author"]["contact"]}
    output = Path(args.output)
    build(metadata, (ROOT / "packaging" / "icon.png").read_bytes(), output, base_url, maintainer)
    found = problems(output)
    if args.verify:
        found += download_problems(read_json(output / "packages.json"))
    if found:
        print("The repository is not ready:", *found, sep="\n  ", file=sys.stderr)
        return 1
    versions = [entry["version"] for entry in read_json(output / "packages.json")["packages"][0]["versions"]]
    print(f"wrote {output} (versions {', '.join(versions)}{', downloads checked' if args.verify else ''})")
    print(f"address for KiCad: {base_url}repository.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

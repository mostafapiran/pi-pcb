# Listing Pi PCB in KiCad's official add-on repository

KiCad's Plugin and Content Manager lists the add-ons whose metadata is merged into
https://gitlab.com/kicad/addons/metadata. Getting Pi PCB listed is a merge request there. The files it
needs are written by `tools/build_package.py --release`.

## Before starting

- KiCad's add-on guide: https://dev-docs.kicad.org/en/addons/
- KiCad's policy on tool-generated content:
  https://dev-docs.kicad.org/en/rules-guidelines/tool-generated-content/

  Pi PCB was written with an AI assistant (see the end of the README). Under that policy the merge
  request is opened by a person; its title, its description and the commit message are that person's
  own words (a translation of text they wrote themselves is fine); the use of the tool is disclosed,
  for example with an `Assisted-by:` line in the commit message; and that person answers the
  reviewers' questions. No agent acts in KiCad's GitLab on its own.
- `description` and `description_full` in `packaging/package.json` are what users read in the Plugin and
  Content Manager. They are also inside the zip, so after rewriting them build and release a new
  version before the merge request.

## Steps

1. `tools/build_package.py --release`, then attach `dist/pi-pcb-<version>-kicad.zip` to the GitHub
   release tagged `v<version>`; the address must be the `download_url` written into the metadata.
2. The build leaves `dist/kicad-metadata/packages/<identifier>/` with `metadata.json` (download address,
   SHA-256 and sizes filled in) and `icon.png` (64 × 64).
3. With an account on gitlab.com, fork https://gitlab.com/kicad/addons/metadata.
4. In the fork, on a new branch (not `main`), add the folder `packages/<identifier>/` with those two
   files, commit and push. The fork's pipeline runs `validate` (schema, identifier, download, hash and
   sizes) and then `build`; the `build` log links to a temporary repository that can be added to the
   Plugin and Content Manager to try the package as users will get it.
5. Open the merge request to `kicad/addons/metadata`: what the add-on does, how it was tested, and that
   an AI assistant was used.
6. Answer the review. After the merge the official repository picks the change up within about a day.

## Later versions

Raise `__version__` in `src/pi_pcb/__init__.py`, build with `--release`, publish the GitHub release, and
add the new entry of `versions` from `dist/pi-pcb-<version>-metadata.json` to the same
`packages/<identifier>/metadata.json` in a new merge request.
Then run `tools/build_repository.py --verify` and push `pcm/`, so that Pi PCB's own repository offers
the update too.

## Pi PCB's own repository

Where gitlab.com cannot be reached (it refuses connections from countries under US export controls),
KiCad can still install and update Pi PCB from a repository of its own, served from GitHub and added
once under **Plugin and Content Manager > Manage…**:
`https://raw.githubusercontent.com/mostafapiran/pi-pcb/main/pcm/repository.json`.

`tools/build_repository.py --verify` writes `pcm/repository.json`, `pcm/packages.json` and
`pcm/resources.zip` from `dist/pi-pcb-<version>-metadata.json`, keeps the versions published before,
checks the files against KiCad's schemas and downloads every version to compare it with its SHA-256
and size. Run it once the archive is attached to the GitHub release, then commit and push `pcm/`.

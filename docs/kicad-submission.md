# Listing Pi PCB in KiCad's official add-on repository

KiCad's Plugin and Content Manager lists the add-ons whose metadata is merged into
https://gitlab.com/kicad/addons/metadata. Getting Pi PCB listed is a merge request there.

## Whose work it is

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

## What has to be true first

| | Check |
|---|---|
| The repository on GitHub is public | open its address in a private browser window |
| The release `v<version>` holds `pi-pcb-<version>-kicad.zip` | the `download_url` of the metadata downloads it without signing in |
| Issues are switched on | the `issues` address of the metadata opens |
| The plugin works | installed from the zip with **Install from File…** in the KiCad version it names |

## Steps

1. `tools/build_package.py --release` leaves `dist/kicad-metadata/packages/<identifier>/` with `metadata.json`
   (download address, SHA-256 and sizes filled in) and `icon.png` (64 × 64). The archive comes out the same on every
   computer, so these figures fit the release that the workflow built from the same commit.
2. Sign in to gitlab.com and fork https://gitlab.com/kicad/addons/metadata. A new account may have to confirm a
   phone number before its pipelines run.
3. Clone the fork, make a branch (not `main`, or parts of the validation do not work), and copy the folder
   `packages/<identifier>/` with its two files into it:

   ```
   git clone https://gitlab.com/<your name>/metadata.git
   cd metadata
   git switch -c pi-pcb
   ```

4. Commit with a message in your own words, disclose the assistant, and push the branch. In the fork,
   **Build > Pipelines** then shows two stages: `validate` checks schema, identifier, download, hash and sizes; the log
   of `build` ends with the address of a temporary repository. Add that address under **Plugin and Content Manager >
   Manage…** and install Pi PCB from it once, as users will.
5. Open the merge request from that branch to `kicad/addons/metadata`, branch `main`, and describe the add-on in your own
   words. Things a reviewer will want to know:
   - what it does for the user, and that it only reads the board (markers are the one thing it adds);
   - that it uses the IPC API (`runtime: ipc`), needs KiCad 10 with the API switched on, and installs `kicad-python` only;
   - that it opens a page in the browser from a server on 127.0.0.1 and sends nothing to the internet;
   - how you tried it: KiCad version, operating system, which boards;
   - that an AI assistant was used, and that you can answer for the code.
6. Answer the review yourself. After the merge the official repository picks the change up within about a day.

## Checking the entry beforehand

The repository's own validator runs on any computer with Python and the packages `jsonschema`, `pillow`, `munch`,
`requests` and `tqdm`, from the folder of the clone:

```
python ci/validate-package.py <identifier> packages/<identifier>/metadata.json
python ci/validate-image.py packages/<identifier>/icon.png
```

It downloads the zip from `download_url`, so the release has to be public by then.

## Later versions

Raise `__version__` in `src/pi_pcb/__init__.py`, add a section to `CHANGELOG.md`, run `examples/make_examples.py`, commit, and
push a tag `v<version>`: the workflow *release* tests, builds and publishes it and adds it to `pcm/`. For KiCad's
repository add the new entry of `versions` from `pi-pcb-<version>-metadata.json` to the same
`packages/<identifier>/metadata.json` in a new merge request.

## Pi PCB's own repository

Where gitlab.com cannot be reached (it refuses connections from countries under US export controls),
KiCad can still install and update Pi PCB from a repository of its own, served from GitHub and added
once under **Plugin and Content Manager > Manage…**:
`https://raw.githubusercontent.com/mostafapiran/pi-pcb/main/pcm/repository.json`.

The workflow *release* keeps it up to date. By hand: `tools/build_repository.py --verify` writes `pcm/repository.json`,
`pcm/packages.json` and `pcm/resources.zip` from `dist/pi-pcb-<version>-metadata.json`, keeps the versions published
before, checks the files against KiCad's schemas and downloads every version to compare it with its SHA-256
and size. Run it once the archive is attached to the GitHub release, then commit and push `pcm/`.

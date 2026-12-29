# Pi PCB

Design review for KiCad and Altium Designer boards, in three places: a button in KiCad's PCB editor, a
command line, and an MCP server for AI agents. It reads the board, checks it against published limits
whose sources it names, and explains each finding in English or Persian.

[فارسی](README.fa.md) · [What it checks](#what-it-checks) · [Install in KiCad](#install-in-kicad) ·
[Altium Designer](#altium-designer) · [Command line](#command-line) · [AI agents](#ai-agents-mcp) ·
[Knowledge library](#knowledge-library) · [How it was verified](#how-it-was-verified) · [Limits](#limits) ·
[Development](#development) · [How this project was made](#how-this-project-was-made)

![The review of the example board in examples/voltage](docs/images/report-en.png)

## What it checks

51 checks in eight groups. Every finding names the objects, the value, the limit and the document
the limit comes from; clicking it selects the items in KiCad.

| Group | Checks |
|---|---|
| Project settings | board setup looser than the maker's limits, unfilled zones, open outline, supply nets in the Default class |
| Circuit | CC resistors of a USB-C port, I²C pull-ups, load capacitors of a crystal, LED without a resistor, open supply pins, bus termination |
| Fabrication | track, via, annular ring, aspect ratio, hole spacing, copper to edge, silkscreen, mask web, open via in pad, copper balance, acute angles, costly small vias, slots — against JLCPCB, PCBWay, OSH Park, Eurocircuits or ECSS-Q-ST-70-12C |
| Power | track and via current along the real copper path (IPC-2152, maximum flow), decoupling distance, spacing for the voltage (IPC-2221C, mains as peak), switching loops, thermal vias |
| Signals | impedance of USB, Ethernet, HDMI, LVDS, radio and other lines from the board's own layer stack, pair skew per interface, pairs running apart, return path over plane gaps, return vias, crystals, crosstalk |
| Interference | connector protection, ground plane, antenna keep-out, ground stitching |
| Assembly and test | thermal relief, fiducials, parts near the edge, uneven pads of small parts, test points, second side, copper under screws, one value in many packages |
| Routing quality | open connections, detours, vias per connection; bus order inversions and congestion as figures |

A check ends as `fail`, `open` (a fact is missing, for example a current), `pass` (with the number of
objects examined) or not applicable. Missing facts are never guessed into a pass.

### Facts the board file does not hold

Currents, voltages, the manufacturer and accepted deviations go into `pi-pcb.json` beside the board
(`pi-pcb profile board.kicad_pcb --output pi-pcb.json` writes one to fill in, and the report page has
a form for it):

```json
{
  "schema": "pi-pcb/profile/1",
  "fab": "jlcpcb-2layer",
  "language": "fa",
  "nets": {
    "+5V": {"current": 2.5},
    "/motor/*": {"current": 1.0},
    "AC_L": {"voltage": 230, "mains": true}
  },
  "waivers": [{"check": "ASM-02", "reason": "Hand-assembled prototype", "approved_by": "N. K."}]
}
```

A waiver needs a reason; it can name objects and an end date.

## Install in KiCad

KiCad 10.0 or later.

1. **Preferences > Preferences > Plugins:** switch on *Enable KiCad API*.
2. Install from Pi PCB's repository, after which KiCad offers new versions as updates:
   **Plugin and Content Manager > Manage…**, add
   `https://raw.githubusercontent.com/mostafapiran/pi-pcb/main/pcm/repository.json`, choose
   **Pi PCB repository** at the top, select Pi PCB, **Install**, then **Apply Pending Changes**.
   Or install a file: **Install from File…** and choose the `pi-pcb-…-kicad.zip` of the
   [releases page](https://github.com/mostafapiran/pi-pcb/releases) (or build it with
   `tools/build_package.py`, see [Development](#development)).
3. KiCad makes a Python environment for the plugin and installs `kicad-python` into it; this needs
   the internet once and takes a minute. Two buttons then appear in the PCB editor's top toolbar:
   **Pi PCB review** (π) and **Pi PCB markers** (π with a red badge).
4. Open a board and press **Pi PCB review**. The report opens in the browser; *Review again*, *Select in
   KiCad* and *Add DRC markers* work while the page is open.
5. **Pi PCB markers** puts the findings straight into **Inspect > Design Rules Checker**: errors as
   errors, warnings and hints as warnings (KiCad has no class of its own for hints; their text says
   "hint"). Each press adds them again; *Delete All Markers* in that window clears them.

The board is only read. KiCad counts added markers as a change to the board, so its title shows an
asterisk until the board is saved or closed; tracks, footprints and zones are not touched.
**Preferences > PCB Editor > Plugins** shows or hides either button.

To make KiCad enforce the limits itself, `pi-pcb rules board.kicad_pcb` writes the manufacturer's
minimums for Board Setup > Constraints and a `.kicad_dru` file with the voltage clearances, creepage of
mains nets and pair skew. KiCad's checker was run on such a file and reported all three kinds.

## Altium Designer

Pi PCB reads a `.PcbDoc` or a `.PrjPcb` by itself; neither Altium nor KiCad has to be installed:

```
pi-pcb review project.PrjPcb --html report.html
pi-pcb review board.PcbDoc --variant "Assembly B"
pi-pcb rules board.PcbDoc                             (writes a .RUL file)
```

- Read from the board: outline, layer stack, pads, vias, tracks, arcs, fills, regions, polygons, split
  planes, keep-out areas, texts, net classes, differential pairs and the design rules.
- Read from the project's schematics: pin names, electrical types and part values. A `.PcbDoc` finds its
  project by itself; without schematics the review goes by net names and says so.
- Messages use Altium's words, layer names and coordinates. The limits come out as a `.RUL` file for
  **Design > Rules**, right-click, **Import Rules**.
- For a command inside Altium Designer that fills the Messages panel and zooms to a finding, see
  **[pi-pcb-altium](https://github.com/mostafapiran/pi-pcb-altium)**, a script with this engine inside.

ASCII boards (`.PcbDoc` saved as ASCII) and Protel 99 files are not read; save them as *PCB Binary* first.

![The review of ODrive v3, a board drawn in Altium Designer](docs/images/report-altium.png)

<sub>The board is [ODrive v3](https://github.com/odriverobotics/ODriveHardware), © 2016 Oskar Weigl, MIT License.</sub>

## Command line

Any Python 3.9 or later, KiCad's own included; no packages to install.

```
"C:\Program Files\KiCad\10.0\bin\python.exe" tools\run.py review board.kicad_pcb --html report.html --lang fa
pip install .    # then: pi-pcb review board.kicad_pcb --json review.json --fail-on error
```

| Command | Does |
|---|---|
| `review` | the review; `--html`, `--json`, `--markdown`, `--only PWR,FAB-01`, `--fab`, `--variant`, `--fail-on error` (exit code 1 for CI), `--drc` |
| `serve` | the page with *Review again* and the facts form |
| `profile` | a `pi-pcb.json` to fill in |
| `rules` | KiCad constraints and custom rules, or a `.RUL` file for Altium |
| `metrics` | routing figures as JSON |
| `calc` | track width or current, via current, resistance, spacing, creepage, impedance of tracks and pairs, critical length |
| `search` | checks, rules, standards and clauses, in English or Persian |
| `fabs` | the manufacturer profiles and where their numbers come from |
| `import` | EAGLE, PADS and others through KiCad's importer |
| `mcp` | the MCP server on stdio |

The JSON report has a versioned shape (`pi-pcb/review/1`); `examples/` holds two small boards with
their reports in both languages and the generated `.kicad_dru`.

## AI agents (MCP)

`pi-pcb mcp` speaks the Model Context Protocol on stdio (revision 2026-07-28 and the earlier
`initialize` revisions). Example client entry, as in `examples/mcp-config.json`:

```json
{"mcpServers": {"pi-pcb": {"command": "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe",
                           "args": ["C:\\path\\to\\pi-pcb\\tools\\run.py", "mcp"]}}}
```

18 tools: `review_board`, `review_open_board`, `select_in_kicad`, `board_metrics`, `manufacturer_fit`,
`profile_template`, `kicad_rules`, `altium_rules`, `run_kicad_drc`, `import_board`, `list_checks`,
`explain_check`, `search_knowledge`, `get_rule`, `get_standard`, `calculate`, `list_calculators`,
`list_manufacturers`. Agents without MCP can call the command line and read the JSON.
[AGENTS.md](AGENTS.md) says how.

## Knowledge library

`tools/build_database.py` builds `database/pcb_knowledge.sqlite` on your computer from the two
collections this project studied (PCB-Design-Rules edition 24 and Untangler) and the free ECSS
standards: 2001 rules in 184 tasks, 512 failure cases, 379 sources, 178 standards with edition and
status, 757 numbered ECSS requirements and tables, 100 calculators, full-text search in English and Persian, and
exports in JSON Lines and CSV. With the library present, `search` and the agent tools also answer
from it. See [database/README.md](database/README.md).

The collections carry no licence, so the library is **not** part of the package and must not be
published; the build script of the package checks that no run of twelve words from them ends up in it.

[database/standards-alignment.md](database/standards-alignment.md) compares the collections with the
standards they name: 29 statements checked, 16 against the standard's own text. Findings: the
collection's current calculator uses the IPC-2221 chart that ECSS calls superseded (27 % optimistic
for outer tracks against IPC-2152); one FET derating rule leaves out a condition; IPC-7351B,
IPC-2152, IPC-4761 and IEC 60950-1 are referenced although no longer maintained or withdrawn.

## How it was verified

- The board reader against KiCad's own pcbnew on nine demo boards: pad positions, net names, track
  lengths and zone areas agree.
- The Altium reader against KiCad's importer on 16 public Altium boards (`tools/compare_altium.py`):
  6675 of 6676 pads (one odd shape without a net), all 4520 plated holes and the routed length of every net on every
  layer agree. On all 16 the reader finds every connection closed, as it should be.
- Connectivity against KiCad's unconnected count on its 18 routed demo boards: equal.
- Fabrication checks against KiCad's DRC with the same limits on six boards: the same counts.
- Current checks on a test board worked out by hand (a 0.3 mm neck carries 1.05 A, one 0.3 mm via
  1.52 A at 10 °C); the ECSS-Q-ST-70-12C annex D example (1 A at 5 °C) is reproduced.
- The impedance solver against exact formulas (within 0.8 %) and an independent finite-difference
  solution of the same cross-sections (within 2 %).
- 132 automated tests (`tests/`) with KiCad's Python 3.11.5 and Python 3.9, 3.10, 3.13 and 3.14.
- The package: plugin.json and metadata.json validated against the schemas KiCad 10 ships, and the entry
  for KiCad's repository with that repository's own validator.
- In KiCad 10.0.8 on Windows: KiCad built the plugin's environment from requirements.txt
  (`kicad-python` 0.9.3) and showed both buttons. On a demo board with 94 footprints and 1293 track
  segments the review read the open board, unsaved changes included, in about a second; *Select in
  KiCad* selected and framed the tracks of a finding; both ways of adding markers reached the
  design rules checker.

**Not yet tested:** KiCad 9, the KiCad plugin on Linux and macOS, installation from KiCad's official
repository (the package is not listed there yet), and the generated `.RUL` file in Altium Designer (it
follows the format of rule files that Altium itself exported).

Speed with KiCad's Python: small boards 1 to 10 s; a 12-layer, 68 MB board about 40 s.

## Limits

It reads geometry, names and pin types. It does not simulate the circuit, does not read datasheets and
does not replace the design rules check of KiCad or Altium. Roles and voltages not declared are inferred
from names and pin types. Impedance follows from the layer stack in the board file: enter the real one.
Manufacturer limits were copied from their pages on 2026-12-28 and change; open the page before
ordering. A passed check is a screening result, not compliance with a standard or permission to
build; insulation of mains circuits needs the product's safety standard and a qualified person.

## Development

```
"C:\Program Files\KiCad\10.0\bin\python.exe" -m unittest discover -s tests      tests
"C:\Program Files\KiCad\10.0\bin\python.exe" tools\build_package.py             dist\pi-pcb-<version>-kicad.zip
"C:\Program Files\KiCad\10.0\bin\python.exe" tools\compare_altium.py --public   the Altium reader against KiCad's importer
"C:\Program Files\KiCad\10.0\bin\python.exe" tools\build_database.py            the local library
"C:\Program Files\KiCad\10.0\bin\python.exe" examples\make_examples.py          the example reports
```

- `src/pi_pcb/` the package, standard library only; `checks/` one module per group;
  `data/checks.json` the texts of the checks (English and Persian), `data/limits.json` the limits with
  their sources, `data/fabs.json` the manufacturers; `altium_*.py` and `cfb.py` the reader of Altium
  files, `impedance.py` the field solver.
- `plugin/` the KiCad action scripts and icons; `packaging/package.json` everything the add-on says
  about itself.
- `.github/workflows/` runs the tests on Windows and Linux (on macOS when *tests* is started by hand),
  and builds and publishes a release when a tag `v<version>` is pushed.

### Publishing in KiCad's repository

`tools/build_package.py --release` writes `dist/pi-pcb-<version>-kicad.zip`, which is attached to the
GitHub release of that version, and `dist/pi-pcb-<version>-metadata.json`, the entry for KiCad's
repository with the download address, size and SHA-256 of that file.

Listing the add-on in KiCad's official repository takes a merge request at
https://gitlab.com/kicad/addons/metadata that adds `packages/<identifier>/metadata.json` and
`icon.png`; [docs/kicad-submission.md](docs/kicad-submission.md) gives the steps. KiCad's
[policy on tool-generated content](https://dev-docs.kicad.org/en/rules-guidelines/tool-generated-content/)
applies there: the merge request, its description and its commit message are written and submitted by
a person who can answer for them.

Keep `sources/`, `database/pcb_knowledge.sqlite`, `database/export/` and the ECSS files out of the
repository (`.gitignore` does this) unless the authors grant a licence.

## How this project was made

The code, the data files and this documentation were written with an AI coding assistant (Claude, by
Anthropic) on the maintainer's computer, and checked with the tests and the runs listed under
[How it was verified](#how-it-was-verified). Reports of a wrong limit or a wrong finding are welcome as
issues.

Altium and Altium Designer are trademarks of Altium LLC. This project is not connected with Altium, nor
with the KiCad project.

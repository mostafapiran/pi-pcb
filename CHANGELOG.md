# Changes

## 0.2.0 (2026-12-29)

New

- Boards and projects of Altium Designer (`.PcbDoc`, `.PrjPcb`): read without Altium or KiCad, with internal planes, design
  rules, net classes, variants, and pins and values from the schematics. Messages use Altium's words, layer names and
  coordinates; `rules` writes a `.RUL` file. A script for use inside Altium Designer is in
  [pi-pcb-altium](https://github.com/mostafapiran/pi-pcb-altium).
- Six checks of the circuit: CC resistors of USB-C ports, I²C pull-ups, load capacitors of crystals, LEDs without a resistor,
  supply pins left open, termination of CAN and RS-485.
- Impedance of USB, Ethernet, HDMI, LVDS, radio and other lines, solved from the board's own layer stack (SIG-07), and
  two calculators for tracks and pairs.
- *Review again* in the header of the report, wherever a program stands behind the page.

Better

- Connections are followed through thermal spokes anywhere on a pad, zones that only touch, and pours that meet the side of
  a track; on KiCad's demo boards the count of open connections now equals KiCad's.
- Several parts with one reference (`REF**`) are told apart, by kind and in the messages.
- A via without a drill of its own takes that of its net class.
- The return path is looked for on every plane a track can refer to, not only on the next layer.
- The loop of a switching regulator is measured at the pin that feeds the converter, no longer at a logic supply.
- A review of one board with two profiles no longer mixes them up, and the same board gives the same findings with the same
  keys every time.
- `--only PWR` selects a whole group, as the README said, and `serve` minds `--lang` and `--fab`.
- A board on a mapped drive or in a linked folder keeps the path its user knows.

Package

- The archive is built the same, byte for byte, on every computer. Tests run on Windows, Linux and macOS.
- `install_size` in the entry for KiCad's repository counts every file, as KiCad's validator does; it refused the old figure.

## 0.1.1 (2026-12-29)

- The description of the package, by the author.

## 0.1.0 (2026-12-29)

- First release: 44 checks for KiCad boards, the KiCad plugin, the command line and the MCP server.

# Board review: demo

**Fix before ordering** · Safety: 0 · Error: 2 · Warning: 6 · Hint: 2 · open: 3

Size: 60.0 × 40.0 mm, 2 copper layers. Judged against: JLCPCB, 1-2 layers.

## Safety

### PWR-04 · Spacing too small for the voltage

- AC_L, AC_N are mains nets. The spacing here covers functional insulation only; basic and reinforced insulation follow the safety standard of the product and need a qualified person.

**Why:** The manufacturer's minimum clearance is for low voltages. Above about 30 V the spacing follows from the voltage.  
**Fix:** Give the net a class with the listed clearance, then reroute what the design rules check reports.
  
**Basis:** IPC-2221C, table 6-1, as entered in KiCad's calculator, panel_electrical_spacing_ipc2221.cpp; IEC 60664-1 creepage table, Weidmueller, Measurement of clearance and creepage distances, table 4. Its 63 V row prints 0,63 for 0,063; corrected here from the neighbouring rows.

## Error

### PWR-04 · Spacing too small for the voltage

- AC_N and AC_L differ by up to 325 V but come within 0.5 mm of each other on F.Cu; IPC-2221C asks for 1.6 mm.
- +60V and GND differ by up to 60 V but come within 0.2 mm of each other on F.Cu; IPC-2221C asks for 0.3 mm.

**Why:** The manufacturer's minimum clearance is for low voltages. Above about 30 V the spacing follows from the voltage.  
**Fix:** Give the net a class with the listed clearance, then reroute what the design rules check reports.
  
**Basis:** IPC-2221C, table 6-1, as entered in KiCad's calculator, panel_electrical_spacing_ipc2221.cpp; IEC 60664-1 creepage table, Weidmueller, Measurement of clearance and creepage distances, table 4. Its 63 V row prints 0,63 for 0,063; corrected here from the neighbouring rows.

## Warning

### PWR-04 · Spacing too small for the voltage

- AC_N is at up to 325 V: IPC-2221C asks for 1.6 mm on external, permanent polymer coating (solder mask), the project rule lets 0.2 mm through.
- AC_L is at up to 325 V: IPC-2221C asks for 1.6 mm on external, permanent polymer coating (solder mask), the project rule lets 0.2 mm through.
- +60V is at up to 60 V: IPC-2221C asks for 0.3 mm on external, permanent polymer coating (solder mask), the project rule lets 0.2 mm through.

**Why:** The manufacturer's minimum clearance is for low voltages. Above about 30 V the spacing follows from the voltage.  
**Fix:** Give the net a class with the listed clearance, then reroute what the design rules check reports.
  
**Basis:** IPC-2221C, table 6-1, as entered in KiCad's calculator, panel_electrical_spacing_ipc2221.cpp; IEC 60664-1 creepage table, Weidmueller, Measurement of clearance and creepage distances, table 4. Its 63 V row prints 0,63 for 0,063; corrected here from the neighbouring rows.

### SIG-01 · Halves of a differential pair differ in length

- USB_D+ / USB_D- (USB 2.0): /USB_D- is 6 mm longer than its partner, about 35.8 ps; keep it within 3.81 mm.

**Why:** The halves then switch at different moments; the receiver sees less signal and the pair radiates.  
**Fix:** Lengthen the short half near the place where the difference arises.
  
**Basis:** TI SPRAAR7 (device tables, Rev. H) and Intel High Speed USB Platform Design Guidelines, per interface, see 'basis'

### EMC-01 · Connector without surge protection nearby

- J1: no protection part was recognised on /USB_D+, /USB_D-.

**Why:** A discharge enters at the connector. The protector has to be the first part it meets.  
**Fix:** Put a TVS or ESD array beside the connector, with a short way to ground.
  
**Basis:** TI SLVA680A, ESD Protection Layout Guide, section 2: TVS close to the source, no unprotected routing or vias in between

### EMC-02 · No continuous ground plane

- There is no filled ground zone on any copper layer.

**Why:** A plane gives every signal a short return and holds the ground of all parts at one level.  
**Fix:** Pour ground on one layer and keep long tracks off it.

## Hint

### CFG-04 · Supply nets use the Default net class

- Supply nets in the Default class with 0.2 mm tracks: 3 (+60V, AC_L, AC_N).

**Why:** A class of their own lets KiCad hold supply tracks and vias to the size the current needs.  
**Fix:** Create a power class in Board Setup, Net Classes, and assign the supply nets to it.

### PWR-01 · Track too narrow for its current

- No current is declared for 3 of the supply nets, so their tracks cannot be judged. Narrowest track and what it carries at 10 C rise: +60V 0.3 mm (1.05 A), AC_L 0.3 mm (1.05 A), AC_N 0.3 mm (1.05 A).

**Why:** A track heats with the square of its current. The width follows from current, copper thickness and the temperature rise you accept.  
**Fix:** Widen the narrow piece, run it as a zone, or share the current between layers.
  
**Basis:** KiCad PCB Calculator, track width formula (Brooks and Adam fit to IPC-2152), tracks_width_versus_current_formula.md; ECSS-Q-ST-70-12C Rev.1, annex D.2, fit of IPC-2152 figure 5-14; checked against example D.1.3, p. 184; ECSS-Q-ST-70-12C Rev.1, 13.6.2a-b (ECSS-Q-ST-70-12_1200240 and _1200467), p. 112; ECSS-Q-ST-70-12C Rev.1, 13.6.4.2c and d (ECSS-Q-ST-70-12_1200470 and _1200471), p. 115. The clause names a track from a via to a plane; this project applies it to any neck of that length between wider copper, because the heat leaves through the ends

### SIG-02 · Differential pair runs apart

- USB_D+ / USB_D- (USB 2.0): 0% of its 40 mm runs side by side.

**Why:** The impedance of the pair holds only while the two tracks run side by side at one gap.  
**Fix:** Route the pair with KiCad's differential pair tool (key 6) and keep obstacles outside it.

## Other checks

- CFG-01 Board setup is looser than the manufacturer's limits: passed (1)
- CFG-02 Copper zones are not filled: not applicable (Nothing on this board falls under this check.)
- CFG-03 Board outline is missing or open: passed (1)
- CIR-01 USB-C port without its CC resistors: not applicable (Nothing on this board falls under this check.)
- CIR-02 I2C bus without proper pull-ups: not applicable (Nothing on this board falls under this check.)
- CIR-03 Crystal without matching load capacitors: not applicable (Nothing on this board falls under this check.)
- CIR-04 LED without a series resistor: not applicable (Nothing on this board falls under this check.)
- CIR-05 Supply pin of a chip not connected: not applicable (Nothing on this board falls under this check.)
- CIR-06 Bus without a termination resistor: not applicable (Nothing on this board falls under this check.)
- FAB-01 Track narrower than the manufacturer makes: passed (18)
- FAB-02 Via smaller than the manufacturer makes: not applicable (Nothing on this board falls under this check.)
- FAB-03 Annular ring too narrow: not applicable (Nothing on this board falls under this check.)
- FAB-04 Hole too deep for its diameter: not applicable (Nothing on this board falls under this check.)
- FAB-05 Holes too close together: not applicable (Nothing on this board falls under this check.)
- FAB-06 Copper too close to the board edge: passed (30)
- FAB-07 Silkscreen text too small to read: passed (6)
- FAB-08 Solder mask between pads too narrow: not applicable (Nothing on this board falls under this check.)
- FAB-09 Open via in a solder pad: not applicable (Nothing on this board falls under this check.)
- FAB-10 Copper unevenly spread over the layers: passed (1)
- FAB-11 Tracks meet at a sharp angle: passed (12)
- FAB-12 Small vias that cost extra: not applicable (Nothing on this board falls under this check.)
- FAB-13 Slot or unplated hole under the manufacturer's minimum: not applicable (Nothing on this board falls under this check.)
- PWR-02 Too few vias where a supply changes layer: not applicable (Nothing on this board falls under this check.)
- PWR-03 Decoupling capacitor far from its pin: not applicable (Nothing on this board falls under this check.)
- PWR-05 Loop of a switching regulator is large: not applicable (Nothing on this board falls under this check.)
- PWR-06 Few thermal vias under a power pad: not applicable (Nothing on this board falls under this check.)
- SIG-03 Fast signal without a return path under it: not applicable (Not judged: the board has no poured plane to refer to (see EMC-02).)
- SIG-04 No ground via where a fast signal changes layer: not applicable (Not judged: the board has no poured plane to refer to (see EMC-02).)
- SIG-05 Crystal placement: not applicable (Nothing on this board falls under this check.)
- SIG-06 Fast signal runs close beside another: passed (2)
- SIG-07 Impedance of a line misses its target: open (Not judged: the board file does not give the thickness of its layers.)
- EMC-03 Radio module's antenna is not free: not applicable (Nothing on this board falls under this check.)
- EMC-04 Ground layers tied by few vias: not applicable (Nothing on this board falls under this check.)
- ASM-01 Through-hole pads joined solidly to a plane: not applicable (Nothing on this board falls under this check.)
- ASM-02 No fiducial marks for machine assembly: not applicable (Nothing on this board falls under this check.)
- ASM-03 Parts close to the board edge: not applicable (Nothing on this board falls under this check.)
- ASM-04 Small parts with uneven copper on their pads: not applicable (Nothing on this board falls under this check.)
- ASM-05 Supply nets without a test point: not applicable (Nothing on this board falls under this check.)
- ASM-06 Few parts on the second side: not applicable (Nothing on this board falls under this check.)
- ASM-07 Copper under a screw head: not applicable (Nothing on this board falls under this check.)
- ASM-08 One value in several packages: passed (4)
- RTE-01 Connections not routed yet: passed (6)
- RTE-02 Track takes a long way round: passed (2)
- RTE-03 Many vias on one short connection: not applicable (Nothing on this board falls under this check.)

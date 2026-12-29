# Board review: demo

**Fix before ordering** · Safety: 0 · Error: 1 · Warning: 1 · Hint: 2 · open: 0

Size: 60.0 × 40.0 mm, 2 copper layers. Judged against: JLCPCB, 1-2 layers.

## Error

### PWR-01 · Track too narrow for its current

- +5V carries 1.6 A, but its copper between the source and the loads allows 1.05 A at 10 C rise. Tightest piece: 0.3 mm on F.Cu, it needs 0.628 mm.

**Why:** A track heats with the square of its current. The width follows from current, copper thickness and the temperature rise you accept.  
**Fix:** Widen the narrow piece, run it as a zone, or share the current between layers.
  
**Basis:** KiCad PCB Calculator, track width formula (Brooks and Adam fit to IPC-2152), tracks_width_versus_current_formula.md; ECSS-Q-ST-70-12C Rev.1, annex D.2, fit of IPC-2152 figure 5-14; checked against example D.1.3, p. 184; ECSS-Q-ST-70-12C Rev.1, 13.6.2a-b (ECSS-Q-ST-70-12_1200240 and _1200467), p. 112; ECSS-Q-ST-70-12C Rev.1, 13.6.4.2c and d (ECSS-Q-ST-70-12_1200470 and _1200471), p. 115. The clause names a track from a via to a plane; this project applies it to any neck of that length between wider copper, because the heat leaves through the ends

## Warning

### PWR-02 · Too few vias where a supply changes layer

- +5V carries 1.6 A, but its vias at (45, 20) allow 1.52 A. Vias there: 1, needed: 2.

**Why:** The plated barrel is thin. One small via carries far less than the wide track that feeds it.  
**Fix:** Add vias in parallel until their copper matches the track or the declared current.
  
**Basis:** ECSS-Q-ST-70-12C Rev.1, 13.6.3f, after IPC-2152 A.3.4 (ECSS-Q-ST-70-12_1200246), p. 114; KiCad PCB Calculator, track width formula (Brooks and Adam fit to IPC-2152), tracks_width_versus_current_formula.md; ECSS-Q-ST-70-12C Rev.1, 13.6.4.2c and d (ECSS-Q-ST-70-12_1200470 and _1200471), p. 115. The clause names a track from a via to a plane; this project applies it to any neck of that length between wider copper, because the heat leaves through the ends

## Hint

### CFG-04 · Supply nets use the Default net class

- Supply nets in the Default class with 0.2 mm tracks: 2 (+5V, VIN).

**Why:** A class of their own lets KiCad hold supply tracks and vias to the size the current needs.  
**Fix:** Create a power class in Board Setup, Net Classes, and assign the supply nets to it.

### EMC-02 · No continuous ground plane

- There is no filled ground zone on any copper layer.

**Why:** A plane gives every signal a short return and holds the ground of all parts at one level.  
**Fix:** Pour ground on one layer and keep long tracks off it.

## Other checks

- CFG-01 Board setup is looser than the manufacturer's limits: passed (1)
- CFG-02 Copper zones are not filled: not applicable (Nothing on this board falls under this check.)
- CFG-03 Board outline is missing or open: passed (1)
- CIR-01 USB-C port without its CC resistors: not applicable (Nothing on this board falls under this check.)
- CIR-02 I2C bus without proper pull-ups: not applicable (Nothing on this board falls under this check.)
- CIR-03 Crystal without matching load capacitors: not applicable (Nothing on this board falls under this check.)
- CIR-04 LED without a series resistor: not applicable (Nothing on this board falls under this check.)
- CIR-05 Supply pin of a chip not connected: passed (2)
- CIR-06 Bus without a termination resistor: not applicable (Nothing on this board falls under this check.)
- FAB-01 Track narrower than the manufacturer makes: passed (10)
- FAB-02 Via smaller than the manufacturer makes: passed (6)
- FAB-03 Annular ring too narrow: passed (3)
- FAB-04 Hole too deep for its diameter: passed (3)
- FAB-05 Holes too close together: passed (3)
- FAB-06 Copper too close to the board edge: passed (19)
- FAB-07 Silkscreen text too small to read: passed (3)
- FAB-08 Solder mask between pads too narrow: not applicable (Nothing on this board falls under this check.)
- FAB-09 Open via in a solder pad: passed (3)
- FAB-10 Copper unevenly spread over the layers: passed (1)
- FAB-11 Tracks meet at a sharp angle: passed (3)
- FAB-12 Small vias that cost extra: passed (3)
- FAB-13 Slot or unplated hole under the manufacturer's minimum: not applicable (Nothing on this board falls under this check.)
- PWR-03 Decoupling capacitor far from its pin: not applicable (Nothing on this board falls under this check.)
- PWR-04 Spacing too small for the voltage: not applicable (Nothing on this board falls under this check.)
- PWR-05 Loop of a switching regulator is large: not applicable (Nothing on this board falls under this check.)
- PWR-06 Few thermal vias under a power pad: not applicable (Nothing on this board falls under this check.)
- SIG-01 Halves of a differential pair differ in length: not applicable (Nothing on this board falls under this check.)
- SIG-02 Differential pair runs apart: not applicable (Nothing on this board falls under this check.)
- SIG-03 Fast signal without a return path under it: not applicable (Nothing on this board falls under this check.)
- SIG-04 No ground via where a fast signal changes layer: not applicable (Not judged: the board has no poured plane to refer to (see EMC-02).)
- SIG-05 Crystal placement: not applicable (Nothing on this board falls under this check.)
- SIG-06 Fast signal runs close beside another: not applicable (Nothing on this board falls under this check.)
- SIG-07 Impedance of a line misses its target: not applicable (Nothing on this board falls under this check.)
- EMC-01 Connector without surge protection nearby: not applicable (Nothing on this board falls under this check.)
- EMC-03 Radio module's antenna is not free: not applicable (Nothing on this board falls under this check.)
- EMC-04 Ground layers tied by few vias: not applicable (Nothing on this board falls under this check.)
- ASM-01 Through-hole pads joined solidly to a plane: not applicable (Nothing on this board falls under this check.)
- ASM-02 No fiducial marks for machine assembly: not applicable (Nothing on this board falls under this check.)
- ASM-03 Parts close to the board edge: not applicable (Nothing on this board falls under this check.)
- ASM-04 Small parts with uneven copper on their pads: not applicable (Nothing on this board falls under this check.)
- ASM-05 Supply nets without a test point: not applicable (Nothing on this board falls under this check.)
- ASM-06 Few parts on the second side: not applicable (Nothing on this board falls under this check.)
- ASM-07 Copper under a screw head: not applicable (Nothing on this board falls under this check.)
- ASM-08 One value in several packages: not applicable (Nothing on this board falls under this check.)
- RTE-01 Connections not routed yet: passed (3)
- RTE-02 Track takes a long way round: not applicable (Nothing on this board falls under this check.)
- RTE-03 Many vias on one short connection: not applicable (Nothing on this board falls under this check.)

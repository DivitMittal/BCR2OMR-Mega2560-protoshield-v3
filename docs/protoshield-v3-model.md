# KS0005 Mega ProtoShield V3 reference model

The selected variant is the **black/yellow Keyestudio KS0005 MEGA ProtoShield
V3 shown in the manufacturer references**. This is a reference reconstruction
for physical assembly planning. It has not been measured against the user's
board and is not a fabrication clone. It supersedes the earlier 192-pad sketch.

Open `hardware/protoshield-v3/KS0005-reference.kicad_pro` or its sibling PCB.
The [annotated component-side view](assets/protoshield-v3-layout.svg) shows hole
positions and reserved regions; hovering over a pad displays its ID.

## Representation

One project-local footprint, `ProtoShield_V3:Mega_ProtoShield_V3`, contains the
fixed substrate geometry. Its instance is locked in a **separate reference PCB**.
This preserves the existing BCR2OMR electrical design and preliminary placement
while making the substrate independently reviewable. Separate conditional
[placement](assembly-placement.md) and [jumper](assembly-wiring.md) drafts now
use this reference; they do not change the source circuit or substrate geometry.

The nominal board envelope is **106 x 56 mm**. Its stepped corner and its
position relative to the grid are photographic estimates. There are no large
mounting holes in this model because none are visible on the selected variant.
The six holes in the existing custom-shield outline were not transferred.

| Model feature | Count / geometry | Evidence level |
| --- | --- | --- |
| General proto holes | 316, distributed over 14 rows x 32 columns, with intentional gaps | Counted in two manufacturer images; 315 automatically matched to metal-pad centres |
| Mega contacts | 82, all shared contact positions agree with the existing Mega template after one translation | Exact relative template geometry; grid registration estimated |
| Female socket mounting positions | 46, adjacent rows offset by 2.54 mm | Concealed drills/offset inferred from photographed construction; verify physically |
| Outer right-hand breakouts | 2 x 20 = 40 | Counted in the photographs; labelled by manufacturer pinout |
| ICSP | 2 x 3 = 6 | Signal order documented; location estimated |
| SMD area | 28 lands in two rows of 14 | Count and fanout numbering documented; pitch/land dimensions estimated |
| Total modeled pads | 518: 490 through-hole positions and 28 SMD lands | Includes the 46 inferred socket positions; not a verified physical drill count |
| Reserved regions | Seven KiCad rule areas | Conservative component/access envelopes |

Reset-button solder terminals and exact built-in LED/resistor lands are not
invented: their occupied areas are reserved instead. Therefore 490 must not be
reported as the exact count of all manufactured board drills.

## Coordinates and alignment

Coordinates use the component side, with **H_R01_C01 at (0,0)**, +X toward the
right-hand digital headers and +Y toward the analog headers. Hole spacing in
each row/column is exactly **2.54 mm**. The last grid position, H_R14_C32, is
(78.74, 33.02) mm. Missing row/column combinations are not physical holes.

`hardware/protoshield-v3/holes.csv` and `holes.json` are the deterministic pad
inventory. `ks0005.json` is the editable source specification. Full source URLs,
image dimensions, original image SHA-256 values, geometry assumptions and
feature confidence are stored there.

The reference PCB places H_R01_C01 at board coordinate (100,100) mm. For a
future overlay on the existing BCR2OMR board, the estimated grid origin is
(107.48,55.90) mm; applying it makes all 82 shared Mega contacts coincide with
the current template. That origin has an **estimated 0.5 mm uncertainty**, not
a certified tolerance. It must be measured before aligning physical leads.

The photo measurement script detects bare metal rings in the original rotated
KS-PHOTO, matches them to the counted inventory and fits an affine transform.
315 of 316 positions match. RMS residual is 0.445 pixels (approximately 0.09 mm
on that image). H_R03_C14 fails the thresholded detector and was checked against
KS-FRONT. The low grid-fit residual does not establish header, board-edge,
finished-hole or socket-body accuracy. Header registration uses an estimated
pin centre and remains less precise than the grid fit.

## Existing connectivity

`connectivity.json` is the authority for substrate topology. It records
manufacturer-documented signal groups. The 28 SMD fanout row/column assignments
and 46 socket-row joins are separately tagged **inferred**. All unspecified pad-to-pad
relations remain **unknown**. No general proto holes have been positively
established as isolated. No central continuous supply rail is assumed.

The KiCad footprint pads intentionally carry no BCR2OMR circuit nets. A missing
net is not evidence of physical isolation. No speculative factory traces are
drawn. This avoids forcing substrate copper into the BCR2OMR schematic and lets
the physical connectivity map distinguish documented, inferred and unknown
connections. See `protoshield-v3-connectivity.md` for groups and queries.

## Obstructions and layers

Seven F.Cu/B.Cu rule areas reserve the upper, lower and right headers, ICSP,
reset button, LED/support components and SMD area. They disallow component
footprints, tracks, vias and copper pours while allowing existing substrate
pads. Their rectangles are conservative estimates, also exported to JSON and
shown on F.Fab / Dwgs.User. The SMD reservation can be explicitly revised when
that area is selected for use; it is not general free proto area.

- F.Cu / F.Mask: component-side manufactured lands, not a jumper route layer.
- B.Cu / B.Mask: solder-side manufactured lands.
- F.Fab / Dwgs.User: fixed-body/access envelopes, labels and coordinate aids.
- Edge.Cuts: nominal reference outline, not a fabrication specification.
- Insulated jumpers and solder bridges: separate assembly records in
  `hardware/assembly-plan/`, with endpoints expressed as physical hole IDs and
  guides on User.1/User.2/User.3. They do not represent substrate copper.

Clearance to the underlying Mega's USB connector, barrel jack and other tall
parts depends on the actual stacking height and remains a physical check.

## Reproduction and checks

```powershell
python tools/generate_protoshield_v3.py
# Use KiCad's bundled Python, which supplies pcbnew:
& '<KiCad bin>/python.exe' tools/build_protoshield_review.py
& '<KiCad bin>/python.exe' tools/validate_protoshield.py
python tools/protoshield_layout_svg.py
python tools/measure_protoshield_photo.py '<downloaded KS-PHOTO.jpg>'
kicad-cli pcb drc --format json -o .validation/substrate-drc.json hardware/protoshield-v3/KS0005-reference.kicad_pcb
```

Validated with KiCad 10.0.7. All 518 pads parse, the footprint is locked, seven
rule areas load, grid pitch is consistent, all 82 shared header contacts align
with the existing template, and repeated generation gives byte-identical PCB
files. DRC reports **0 violations / 0 unconnected items** for the standalone
substrate. With no circuit nets or tracks, that is a syntax/geometry check,
not validation of the unknown copper topology. The existing circuit's DRC
baseline is a separate result.

Konnect MCP `get_board_info` and `get_component_pads` inspect the standalone
substrate through the actual stdio protocol. The responses are file-backed;
live KiCad IPC has not been established. Top and bottom KiCad renders were
reviewed against the front/back references. Automated UI control is unavailable
in this session; KiCad's first-run setup prevented an interactive editor review.

## Physical validation before placement

- [ ] Confirm the user's board matches this KS0005 layout and header revision.
- [ ] Measure the nominal 106 x 56 mm envelope and stepped corner.
- [ ] Confirm the 316-hole grid mask, particularly H_R03_C14.
- [ ] Measure grid-to-header registration and the inferred 46 socket drills.
- [ ] Confirm no additional mounting holes exist on the actual board.
- [ ] Check finished drill sizes and permitted component-lead diameters.
- [ ] Confirm all 28 SMD fanout connections, pitch, orientation and land sizes.
- [ ] Continuity-test 5V, GND, 3V3, VIN, RESET and ICSP breakouts.
- [ ] Continuity-test unknown proto-pad groups; do not assume isolation.
- [ ] Verify reset/LED/header access envelopes and stack-height clearances.

The model is ready for substrate review with these uncertainties visible.
Physical confirmation is needed before trusting a component-placement or
jumper-assembly plan. The separate placement and wiring drafts are available
for review, but do not replace these physical checks or establish readiness
for soldering.

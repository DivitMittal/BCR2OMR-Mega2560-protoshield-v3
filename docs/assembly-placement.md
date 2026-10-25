# BCR2OMR ProtoShield assembly placement draft

This branch supplies a separately editable placement for the photographed
KS0005 substrate. The original BCR2OMR schematic, PCB, component values,
Arduino signal selection and J8 pin order are unchanged.

Open `hardware/assembly-plan/BCR2OMR-placement.kicad_pro`. The SUBSTRATE
footprint is locked; the sixteen add-on footprints are independently editable.
The original schematic remains in `hardware/BCR2OMR Mega2560 Circuit`.

Views: [component side](assembly-views/placement-top.svg) and
[mirrored solder side](assembly-views/placement-bottom.svg). The 3D preview is
[placement-top.png](assembly-views/placement-top.png). Hover over SVG pads for
reference, pin number and physical hole ID.

`component-holes.csv` in the assembly-plan directory is the pin-to-hole
installation table. `placement.json` contains the exact positions, courtyards,
source schematic connectivity, source hashes and selected host terminations.

The layout has 16 components, 47 distinct occupied proto holes and 20 active
assembly nets. All leads land exactly on modeled 2.54 mm grid holes. Arduino,
Kern and Cognex/24 V parts are kept in separate regions, with PC817s on the
domain boundaries. J8 is the unchanged mixed-domain external-connector bay;
pins 1–4 remain unused. This is not an isolation/creepage certification.

Q2 uses the stock KiCad TO-92_Inline_Wide footprint only in this assembly view.
Its three leads must be formed to 2.54 mm spacing. Pin numbers and nets remain
1/2/3 exactly as in the original 2N7000 design. Confirm the actual transistor's
package and lead order before soldering. The unchanged stock footprint is
vendored in `Assembly.pretty` for portability; other packages are copied from
the original PCB rather than replaced.

## Editing and regeneration

Move/rotate the add-on footprints in the standalone placement board. To keep a
change reproducible, put its pin-1 hole and rotation in `placement-spec.json`
under `fixed` and remove it from `free_order`. Keep the domain's reference list
so its electrical-domain classification is preserved. Regeneration writes
the generated placement PCB, so preserve manual changes in the spec first.

```powershell
& '<KiCad bin>/python.exe' tools/build_assembly_placement.py
python tools/assembly_views.py
kicad-cli pcb drc --format json -o .validation/placement-drc.json hardware/assembly-plan/BCR2OMR-placement.kicad_pcb
& '<KiCad bin>/python.exe' tools/validate_assembly_placement.py
```

The generator checks exact schematic/PCB connectivity partitions before using
the original footprint geometry. It places a fixed connector/opto skeleton,
then searches legal hole/rotation candidates for the remaining components and
reduces total connection length without changing circuit topology. Shared
substrate pads receive instance-only circuit-net annotations; no factory
copper, substrate hole geometry or source library is altered.

## Validation limits

Independent checks load the generated board and compare actual lead positions
with the immutable hole map: 47 unique matches, zero courtyard collisions,
zero fixed-keepout collisions, unchanged source hashes and zero native tracks.
Konnect MCP also inspected U1/U2/U3/Q2/J8 through file-backed board tools.

Native DRC reports 209 items and 26 unconnected connections in this view. The
items are co-located representations of the same physical hole, commercial
proto pads beneath component bodies, and legend/mask overlays. They are not
hidden or reported as a DRC pass. `placement-validation.json` categorizes them
and rejects unexpected geometric/electrical conflicts. These files are not
manufacturing outputs; the wire-planning branch represents assembly wires on
separate user drawing layers, not conventional PCB copper.

The manufactured proto copper is not continuity-verified. Before soldering,
map all occupied holes and prove that factory copper does not short different
nets or isolation domains. Also verify the actual shield variant, header/grid
offset, hole diameters, connector access and stack height. Candidate socket/SMD
fanout joins are not used to complete any assembly connection. The ambiguous
photo-detection hole H_R03_C14 is excluded from the placement candidates.

This project intentionally stops at placement. The separate
[wiring project](assembly-wiring.md) adds the jumper/bridge connection plan
alongside it on `main`.

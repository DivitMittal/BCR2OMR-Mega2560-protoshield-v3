# BCR2OMR ProtoShield assembly wiring draft

Open `hardware/assembly-plan/BCR2OMR-wiring.kicad_pro` to work on the wiring
overlay. The placement-only project remains alongside it, unchanged. The
placement and optimized wiring projects are both available on `main`.

Start with the [mirrored solder-side overview](assembly-views/wiring-bottom.svg)
or [PNG overview](assembly-views/wiring-bottom.png). To inspect one circuit net
at a time, use the [individual net-view index](assembly-views/net-index.md).
There are twenty separate SVG net views. A
[top-side projection](assembly-views/wiring-top-projection.svg) and
[native KiCad plot](assembly-views/wiring-kicad.svg) are also included.

## What is routed

The draft connects **all 20 active assembly nets** using **24 insulated
jumpers and two short soldered lead bridges**. Their 26 centreline paths total
approximately 452 mm, excluding service allowance and three-dimensional bends.
No normal PCB copper tracks or vias are introduced.

This optimized variant reduces the earlier draft from 23
crossovers to two while preserving placement and every connection endpoint.
See [crossover minimization](crossover-minimization.md) for the comparison,
search limits and spacing checks. The earlier paths are preserved in
`hardware/assembly-plan/crossover-baseline.json` and the before-optimization views.

| KiCad layer | Meaning |
| --- | --- |
| User.1 | Insulated solder-side jumpers |
| User.2 | Short soldered component-lead bridges |
| User.3 | Wire identifiers W01–W26 |
| F.Cu / B.Cu | Existing substrate/component landing pads, not assembly jumper paths |

Each wire is a named KiCad group such as `W01 | +24VDC OmronPS`. Twenty parent
`NET ...` groups collect the wires by circuit net. This lets you select and
edit individual wires or whole nets. The SUBSTRATE footprint remains locked.

`hardware/assembly-plan/wire-list.csv` lists wire ID, circuit net, physical
pin/lead endpoints, hole IDs, path length and suggested initial cut length.
`wiring.json` additionally holds every bend coordinate and construction note.
Coordinate values always use the original component-side frame; bottom SVGs
mirror the geometry and keep text upright. Do not reverse pin numbering when
working from the solder side.

The two lead bridges are:

- W24: R3 pin 2, H_R05_C20, to U1 pin 1, H_R05_C19.
- W26: R5 pin 2, H_R11_C20, to U3 pin 4, H_R11_C19.

The other paths require intact insulation. There are **two explicitly recorded
crossings** and no different-net parallel path overlaps. `overpass-list.csv`
states which wire passes above which, using component-frame coordinates.
Crossings are not junctions. Physical overpass height and stacking clearance
still require inspection; the drawing is not a three-dimensional clearance
proof. Bridges should be installed before insulated jumpers; higher numbered
jumpers pass over earlier jumpers where the overpass list says so.

## Editing and regeneration

Manual KiCad edits stay in the wiring board. For reproducible regeneration,
put custom bend coordinates in `wiring-spec.json` under `path_overrides`, keyed
by W01–W26. Keep the exact existing first/last endpoint coordinates. The builder
rejects changed terminations; validation checks path/joint clearance and net
coverage. Regeneration overwrites the generated wire board and lists, so
preserve manual path changes in the overrides before rerunning it.

```powershell
& '<KiCad bin>/python.exe' tools/build_assembly_wiring.py
& '<KiCad bin>/python.exe' tools/validate_assembly_wiring.py
python tools/assembly_views.py
```

Paths retain the original minimum-spanning connection tree for each net,
then use a quarter-pitch grid to avoid other solder joints and fixed-access
regions. Header terminations have narrow escape corridors. The crossover
optimizer searches routing orders with a high overpass penalty and checks
continuous spacing; its selected paths are stored as overrides. These are flexible wire guides, not
fabrication-precise wire shapes. Suggested cut lengths include an 8 mm service
allowance, rounded up to 5 mm; trim after fitting the actual board.

## Checks and assembly conditions

Independent graph checks find zero planned opens and zero cross-net joins
across the twenty active nets. All 26 endpoints pairs match the schematic's
reference/pin membership. The wire board preserves every component's position,
rotation, value and pad net from the placement board. Native KiCad user-layer
segments match the wire list exactly; there are zero copper tracks/vias.
Konnect MCP inspected U1/U2/U3/Q2/J8 in the wire board using file-backed tools.

Native DRC still reports the assembly overlay's 209 items and 26 unconnected
connections: duplicate representations of shared holes, proto pads below
bodies, and non-manufactured legend/mask overlaps. User-layer wire guides do
not make KiCad copper connections. This is not hidden or presented as a DRC
pass; the independent graph result validates the proposed assembly topology,
not undocumented manufactured copper. See `wiring-validation.json` and
`placement-validation.json` for explicit results and limitations.

Before soldering, verify the shield variant, occupied-hole copper groups,
header/grid registration, drilled holes, Q2 lead forming/pin order and stack
height. Do not rely on inferred socket-row or SMD fanout connections. Never
tie Arduino GND to Kern GND: the planned graph keeps the domains distinct.
Every jumper endpoint refers to a pad/component-lead joint; it does not imply
forcing an extra wire into an already occupied drill. The manufactured copper
and three-dimensional overpasses are unverified, so this remains a conditional
draft and is not ready to energize.

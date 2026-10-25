# Jumper crossover minimization

This optimized plan keeps the component placement, all 26 connection endpoint pairs,
20 circuit nets, two short lead bridges and the locked substrate unchanged.
Only insulated jumper paths are optimized. The earlier `assembly-wiring` draft
remains in `crossover-baseline.json` and the before-optimization views for
comparison; the optimized wiring project is now available on `main`.

| Metric | Original draft | Optimized draft |
| --- | --- | --- |
| Crossovers | 23 | 2 (91.3% fewer) |
| Total centreline length | 381.3 mm | 452.4 mm (18.7% longer) |
| Insulated jumpers / lead bridges | 24 / 2 | 24 / 2 |
| Fully connected circuit nets | 20 | 20 |
| Wire overlaps | 0 | 0 |

The search tried 1,200 routing orders with seed 17 and a 20 mm equivalent
crossing penalty. Of these, 980 complete candidates passed the continuous
wire-spacing checks. Attempt 366 was selected. The smallest separation outside
declared joint/overpass regions is 1.027619 mm, exceeding the configured 0.8 mm.
Two is the best result found in this search, not a proven minimum.

The remaining crossings, in component-side millimetres, are:

| Overpass | Above | Below | X | Y |
| --- | --- | --- | --- | --- |
| C01 | W03 | W02 | 44.450 | -0.635 |
| C02 | W16 | W08 | 54.610 | 13.970 |

At C01 both wires belong to separate Arduino circuit nets. At C02 both belong
to separate Kern circuit nets. Neither crossing joins the isolation domains.
The insulation and physical overpass height still require checking.

Open `hardware/assembly-plan/BCR2OMR-wiring.kicad_pro` to
inspect the optimized overlay. Use the [solder-side overview](assembly-views/wiring-bottom.svg),
[original overview](assembly-views/wiring-bottom-before.svg) and
[individual net views](assembly-views/net-index.md). Red Cxx rings identify
overpasses; hovering gives the over/under wire IDs. Coordinates and hole IDs
retain the component-side convention even in the mirrored solder-side views.

## Search and limits

The original routing used a small congestion penalty. The new deterministic
search tries different routing orders and a much larger crossing penalty.
It ranks complete acceptable candidates by crossover count, then wire length,
then bends. It rejects positive-length parallel overlaps, same-net crossings
away from shared terminals, and wires running too close together. No net is
completed using undocumented factory copper.

The initial hard-obstacle search tried 180 orders and routed at most 23 of 26
connections; see `crossover-planar-search.json`. This is a failed search, not
proof that a zero-crossover layout is impossible. The subsequent search allows
explicit insulated overpasses when necessary. Its finite search, fixed
placement and fixed spanning-tree endpoint pairs do not prove a global minimum.

Wire centrelines must be at least 0.8 mm apart outside 1.6 mm radius disks at
intentional shared terminals and explicitly recorded overpasses. These disks
declare where a 2D spacing test cannot establish clearance: they do not assert
3D separation. Real wire diameter, insulation, bend radius and stack height
must be checked on the physical shield. The 0.635 mm routing grid is a guide
for flexible wire bends, not a requirement to solder at intermediate holes.

## Reproduce and validate

Run from the repository root, with KiCad's bundled Python:

```powershell
& '<KiCad bin>/python.exe' tools/optimize_assembly_crossovers.py --attempts 1200 --solutions 3 --seed 17 --spacing-mm 0.8 --crossing-penalty-mm 20
& '<KiCad bin>/python.exe' tools/build_assembly_wiring.py
& '<KiCad bin>/python.exe' tools/validate_assembly_wiring.py
python tools/validate_assembly_crossovers.py
python tools/assembly_views.py
```

The optimizer saves complete path overrides in `wiring-spec.json`; no optimizer
run is needed to reproduce the reviewed board and wire list from those paths.
`crossover-baseline.json` preserves the original connection/path data.
`crossover-optimization.json` records the search result, and
`crossover-validation.json` independently checks the final continuous segments,
including intersections at bends and collinear overlaps. Its crossing points
must match the builder's overpass list exactly. It also checks that endpoint
pairs, bridge types and the placement hash match the original draft.

The logical wiring validator separately checks every net, all lead-to-hole
positions, solder-joint clearance, board boundary and fixed keep-outs against
the generated KiCad board. KiCad User.1/User.2 drawings remain assembly guides;
they do not create fabricated copper or clear native DRC's unrouted items.

Physical shield copper, header/grid registration and the remaining overpass
heights still need confirmation before assembly. Review this routing branch
before any subsequent placement optimization or physical wiring.

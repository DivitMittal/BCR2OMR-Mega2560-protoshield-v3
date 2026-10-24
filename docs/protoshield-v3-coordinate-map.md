# Mega ProtoShield V3 coordinate map

> Current coordinates: see `protoshield-v3-model.md` and the generated
> `hardware/protoshield-v3/holes.csv`. The section below describes the retired
> 192-pad sketch and is retained only as history; do not use its coordinates.

The generated `ProtoShield_V3:Mega_ProtoShield_V3` footprint uses the
component/front side and is intentionally an immutable substrate reference.

- Board origin: top-left of the nominal 106.0 x 56.0 mm KS0005 outline.
- Main pad origin: `H_R01_C01` at `(28.00, 15.00)` mm.
- Rows increase toward the lower board edge; columns increase toward the right.
- Pitch: 2.54 mm (0.1 in) in both axes.
- Candidate visible main field: `H_R01_C01` through `H_R08_C24`; confirm the
  count and origin against a physical board before using it for assembly.
- `ICSP_1` is the square pin; numbering proceeds left-to-right, then top-to-bottom.

All `H_Rxx_Cyy` pads are deliberately separate KiCad pads. The current
evidence establishes that the selected board has both connected and unconnected
proto holes but does not establish which visible groups are joined.  Treat every
one of these pads as having UNKNOWN connectivity. Separate KiCad pad numbers
do not prove physical isolation. No pair may be declared connected or isolated
from this sketch alone.

Layer convention for future assembly work:

- F.Cu/F.SilkS: component/front side and reference geometry.
- B.Cu/B.SilkS: solder side; do not use normal PCB tracks to represent jumpers.
- The commercial board's copper is a fixed substrate; use this map and the
  connectivity report as the authority.
- Future insulated jumpers and solder bridges must be documented as assembly
  wiring, separately from the substrate footprint.

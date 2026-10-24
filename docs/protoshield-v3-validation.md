# ProtoShield V3 model validation

> Historical results below describe parsing and a baseline DRC only. They do
> not validate physical fidelity. See `protoshield-v3-audit.md` for the audit.
> The photo-derived replacement and its current generation/validation commands
> are documented in `protoshield-v3-model.md`. The old regeneration guard has
> been superseded by the explicit per-feature uncertainty specification.

## Automated checks

Run from the repository root on 2026-10-25:

```powershell
python tools/generate_protoshield_v3.py
kicad-cli fp export svg --footprint Mega_ProtoShield_V3 `
  --layers F.Cu,F.SilkS,F.Fab `
  -o .validation `
  "hardware/BCR2OMR Mega2560 Circuit/ProtoShield_V3.pretty"
kicad-cli pcb drc "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pcb"
```

Results:

- The generated footprint exported successfully to SVG, confirming that KiCad
  parsed `Mega_ProtoShield_V3.kicad_mod`.
- The generator produced 192 named `H_Rxx_Cyy` pads (24 columns x 8 rows), all
  exactly 2.54 mm apart in both axes.
- The existing BCR2OMR board DRC reports 46 pre-existing violations and 34
  unconnected items.  The substrate footprint is intentionally library-only at
  this stage, so it does not modify that board or add to its DRC result.
- Konnect v0.13.0 was started over MCP, initialized successfully, and exposed
  its project/config starter toolset.  No KiCad IPC socket was active, so no
  live-UI mutation was attempted.

## Deliberate integration boundary

The project library table registers `ProtoShield_V3`; the footprint is not yet
placed into `BCR2OMR Mega2560 Circuit.kicad_pcb`.  This preserves the existing
preliminary BCR2OMR placement exactly, avoids asserting an unverified offset
between the existing 101.6 x 53.34 mm Mega outline and the KS0005's nominal
106 x 56 mm outline, and prevents unverified hole positions from contaminating
the current electrical design.

Place and lock the footprint only after the physical-validation checklist in
`protoshield-v3-evidence.md` establishes the board-edge and grid origin offset.
At that point the footprint is reusable and deterministic: revise the constants
in `tools/generate_protoshield_v3.py`, regenerate it, and place the resulting
footprint once at the measured origin.

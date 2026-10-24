# KS0005 reference-model validation

Current model: `protoshield-v3-model.md`. Machine-readable geometry results are
in `hardware/protoshield-v3/geometry-validation.json`, and source-image centre
measurements are in `photo-measurements.json` in the same directory.

Validated with KiCad 10.0.7:

- One locked substrate footprint loads with 518 pads: 490 through-hole
  positions (including 46 inferred concealed socket positions) and 28 SMD lands.
- Seven fixed-hardware/access keepout regions load.
- All 316 general holes follow the 2.54 mm row/column grid, with unique IDs
  and no duplicate pad centres. Missing grid intersections remain absent.
- All 82 shared Mega contact coordinates agree with the original circuit
  template after a single translation, within numeric roundoff.
- Original source-photo pixels match 315/316 counted general holes; the
  affine fit has 0.445-pixel RMS residual. H_R03_C14 was reviewed in KS-FRONT.
- Consecutive footprint/PCB regeneration produces byte-identical files.
- Standalone substrate DRC: 0 violations / 0 unconnected items.
- Konnect MCP returns 518 pads for SUBSTRATE, with `source=file`.
- Top/bottom KiCad renders were visually inspected against reference imagery;
  the annotated SVG also shows reserved body/access regions.
- The BCR2OMR schematic and circuit PCB remain byte-identical to the baseline.

This validates parseability, model consistency and template agreement. Pads
intentionally have no circuit nets, so DRC cannot validate unknown manufactured
copper or prove an assembly plan. Header/grid registration, concealed socket
holes, drill sizes, SMD lands, fixed-body dimensions and stack clearances need
physical confirmation. Candidate SMD fanout/socket joins remain unknown in
queries until verified.

The circuit board's historical DRC result (46 violations and 34 unconnected
items) is separate from the substrate result. The earlier 192-pad sketch and
tool-discovery-only MCP run were insufficient; see the historical audit for
that correction. Live IPC and interactive KiCad editor review have not been
established; GUI launch reached first-run setup in this environment.

Commands to reproduce the model and checks are in `protoshield-v3-model.md`.

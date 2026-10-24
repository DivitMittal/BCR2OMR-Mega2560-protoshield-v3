# ProtoShield V3 draft audit

> Historical audit of the former 192-pad sketch. The replacement reconstruction,
> current counts and remaining physical checks are in `protoshield-v3-model.md`.

The earlier handoff overstated progress. The substrate model is incomplete.
The current 192-pad footprint is a diagnostic sketch, not a verified KS0005
hole map, and must not guide physical placement or wiring.

## Findings

| Item | Actual status | Required correction |
| --- | --- | --- |
| 106 x 56 mm envelope | Manufacturer nominal dimension, not a measured outline | Account for the visible stepped corner and board-edge offsets |
| 24 x 8 pad field | Arbitrary partial rectangle; no counting evidence | Enumerate all visible holes, including interrupted and peripheral areas |
| Origin (28, 15) mm | No measurement provenance | Register a source image to known header pitch and fit residuals |
| 1.0 mm drill, 1.8 mm pad | Assumed values | Label assumptions and measure the actual finished holes |
| ICSP (7, 7) mm | Arbitrary location and numbering | Use the manufacturer's signal-labelled orientation and registered image centers |
| Isolated pads | Not proven | Encode UNKNOWN distinctly from confirmed isolation |
| Mega headers | Existing board has R3 10-pin PWM and 8-pin power headers | Photo shows 8-pin PWM and 6-pin power groups; match shared signals individually |
| Mounting holes | Existing board has six 3.2 mm NPTH holes | Large mounting holes are not evident in selected KS0005 photos; do not transplant them |
| 28-pin area | Missing from footprint | Model the visible SMD lands and breakout holes; do not invent a separate DIP area |
| Fixed components/obstructions | Missing | Add reset, LEDs, headers, ICSP and conservative placement envelopes |
| Copper topology | No validated pad groups | Publish a three-state topology map: connected, isolated, unknown |
| Integration | Library registration only | Produce a separate substrate board for review before touching the circuit board |
| Visual validation | Earlier SVG export was never visually inspected | Compare a rendered substrate with the cited component/solder-side images |

Sources for the photo observations:

- [Manufacturer front image](https://docs.keyestudio.com/projects/KS0005/en/latest/_images/image-20251114151812668.png)
- [Manufacturer pinout image](https://docs.keyestudio.com/projects/KS0005/en/latest/_images/image-20251114151910529.png)
- [Manufacturer product photograph](https://ueeshop.ly200-cdn.com/u_file/UPAH/UPAH808/2108/photo/39e3fef523.jpg)

These observations identify discrepancies; they do not establish metrology.
The manufacturer wiki, its migrated documentation and its product page have
one publisher, so their agreement is not independent corroboration.

## Actual MCP use

Previously Konnect was only initialized and its tools listed. No board
inspection or editing tool was called during the original model generation.

The continuation calls the following tools through the real Konnect stdio MCP
protocol, with `notifications/initialized` after the initialize exchange:

- `get_installation_info`, `list_toolboxes`, `load_toolset`;
- `get_project_info`, `get_board_info`;
- `get_component_pads` for J1, J2 and J7;
- `launch_kicad_ui`, `check_kicad_ui`.

The serving build is Konnect 0.13.0, commit
`6bbe3e4f890ba1d37c0e5d5f38ccd03d90958c9e`, and it detects KiCad CLI 10.0.7.
Board/pad responses explicitly report file-backed inspection. No responsive
IPC connection has been demonstrated. The first UI launch failed because
`kicad.exe` was absent from PATH. Supplying the installed binary directory in
the server process environment allowed launch; no persistent PATH change was
made. KiCad manager exposed a first-run setup window. The PCB editor was also
launched directly. Launch is not evidence of completed interactive validation.

Reproduce the MCP audit with:

```powershell
python tools/audit_konnect.py --konnect <path-to-konnect.exe> `
  --kicad-bin <KiCad-bin-directory> --output .validation/konnect-audit.json
```

Add `--open-ui` to request the manager launch and health check. The JSON log
contains the actual requests and responses, including tool failures.

## Board baseline and visual inspection

KiCad's bundled Python `pcbnew.LoadBoard` loads the current circuit board and
reports zero tracks/vias, six mounting footprints and the existing connector
groups. It reports 10 pads in J2, 8 in J1 and 36 in J7. The footprint model has
not been placed in this board.

`kicad-cli pcb render --side top` generated a PNG of the existing BCR2OMR board,
which was visually inspected in this continuation. It shows the existing
shield outline, six mechanical holes and preliminary circuit placement. U1's
placement conflicts with the MH3 area, consistent with the historical baseline
DRC. The view contains no proto grid, reset circuitry or other KS0005 substrate
features. Existing circuitry and placement remain unchanged.

The earlier DRC result (46 violations and 34 unconnected items) belongs to the
existing circuit board. It is not a DRC pass for a substrate model. Similarly,
successful footprint SVG export proves syntax compatibility only.

## Readiness

- Research: partially complete, with board-variant differences identified.
- Reusable substrate: not ready.
- Physical hole and connectivity maps: not ready.
- BCR2OMR placement: original preliminary positions, not validated on a shield.
- Routing/jumper planning: not started, as required by the substrate-only task.

The next engineering step is image registration and a full hole inventory for
one identified physical variant, then a standalone substrate board and visual
comparison. Confirming which variant the user owns avoids modeling a different
header/outline revision. Continuity of undocumented factory copper needs either
trace-readable solder-side evidence or physical continuity measurements.

# KS0005 physical coordinate map

View from the component side. **H_R01_C01 is (0,0) mm**, +X points toward the
right-hand digital connectors and +Y points toward the analog connectors.
Pitch is 2.54 mm. H_Rxx_Cyy is at `((yy-1)*2.54, (xx-1)*2.54)` mm.

The general grid spans 14 rows and 32 columns but has intentional gaps:

| Rows | Existing columns | Count |
| --- | --- | --- |
| R01–R02 | C01–C06 | 12 |
| R03–R04 | C01–C21 | 42 |
| R05 | C01–C32 | 32 |
| R06–R10 | C09–C32 | 120 |
| R11–R12 | C01–C32 | 64 |
| R13–R14 | C10–C32 | 46 |
| Total | | 316 |

For example, H_R12_C07 is (15.24,27.94) mm. H_R06_C01 does not exist.

| Prefix | Physical meaning |
| --- | --- |
| H_Rxx_Cyy | General through-hole at the row/column intersection |
| M_<signal> | Mega contact on upper/lower edges, e.g. M_D07, M_A00 |
| M_RIGHT_Rxx_Cy | 18-row, 2-column Mega contact group; R01 is 5V |
| F_<signal> | Inferred occupied female socket mounting position adjacent to M_<signal> |
| B_RIGHT_Rxx_Cy | 20-row outer breakout pair; rows 19/20 are extra GND/5V |
| ICSP_Rx_Cy | Two rows x three columns, component-side left to right |
| SMD_nn | Land 01–28; see connectivity report for orientation |

`hardware/protoshield-v3/holes.csv` and `holes.json` list every modeled pad,
coordinates, role, labelled signal and evidence. Missing grid IDs are rejected
by `python tools/query_protoshield.py <ID>`.

The separate review board places H_R01_C01 at (100,100) mm. The estimated
origin for overlay on the existing circuit PCB is (107.48,55.90) mm, giving
exact agreement of the 82 shared Mega contact positions after translation.
Grid-to-header registration still has estimated 0.5 mm uncertainty.

The outline extends from (-4.1,-8.6) to (101.9,47.4) mm, with a stepped right
corner. Those offsets are estimated; only 106 x 56 mm is manufacturer nominal.

No-net pads are not necessarily physically isolated. Consult
`protoshield-v3-connectivity.md` and `connectivity.json` for documented,
inferred and unknown relations. Fixed keepout regions and source assumptions
are in `ks0005.json`; layer conventions and physical checks are in
`protoshield-v3-model.md`.

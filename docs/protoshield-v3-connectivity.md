# KS0005 substrate connectivity map

`hardware/protoshield-v3/connectivity.json` is generated alongside the physical
pad inventory. It is separate from BCR2OMR electrical nets. Status distinguishes
manufacturer-documented intended joins from inferred joins and unknown copper.
No continuity measurements of a physical shield have been made.

| Group | Members / source |
| --- | --- |
| 5V | M_5V; ICSP_R1_C1; M_RIGHT_R01_C1/C2; B_RIGHT_R01_C1/C2 and B_RIGHT_R20_C1/C2; KS-PINOUT labels |
| GND | M_GND_TOP; M_GND_1/2; ICSP_R1_C3; M_RIGHT_R18_C1/C2; B_RIGHT_R18_C1/C2 and B_RIGHT_R19_C1/C2; KS-PINOUT labels |
| RESET | M_RESET and ICSP_R2_C3; button function is documented but solder terminals are not modeled |
| D50 | M_RIGHT_R16_C1, B_RIGHT_R16_C1 and ICSP_R2_C1 |
| D51 | M_RIGHT_R16_C2, B_RIGHT_R16_C2 and ICSP_R1_C2 |
| D52 | M_RIGHT_R17_C1, B_RIGHT_R17_C1 and ICSP_R2_C2 |
| D22–D53 | Matching M_RIGHT and B_RIGHT signal IDs, as listed individually in holes.csv |
| 3V3 / VIN | M_3V3 / M_VIN; no undocumented internal distribution geometry is assumed |
| Female socket pairs | F_<signal> to M_<signal>; inferred construction, kept separate from documented groups |

The built-in power indicator and D13 indicator are documented functions.
Resistor values, LED polarity/terminal coordinates, and hidden copper paths
remain unresolved. There are no invented LED or reset solder-pad nets.

The manufacturer's KS-PINOUT gives the chip connection sequence. The following
association with our row/column IDs is a candidate interpretation, not a
trace-verified join; these groups are in `inferred_groups` and queries remain
`unknown` until continuity establishes the exact breakout holes:

| SMD pin(s) | Through-hole fanout |
| --- | --- |
| 1, 3, 5, 7, 9, 11, 13 | H_R11_C01 through H_R11_C07, respectively |
| 2, 4, 6, 8, 10, 12, 14 | H_R12_C01 through H_R12_C07 |
| 27, 25, 23, 21, 19, 17, 15 | H_R03_C01 through H_R03_C07 |
| 28, 26, 24, 22, 20, 18, 16 | H_R04_C01 through H_R04_C07 |

SMD_01 is the lower-left land in the component-side view; SMD_14 is lower-right,
SMD_15 upper-right and SMD_28 upper-left. The upper through-hole sequences are
not simply left-to-right sequential pin numbers.

Queries:

```powershell
python tools/query_protoshield.py H_R12_C07
python tools/query_protoshield.py H_R03_C01 SMD_27
# -> unknown, with the candidate fanout interpretation listed as evidence
python tools/query_protoshield.py H_R05_C10 H_R05_C11
# -> unknown, not isolated
python tools/query_protoshield.py F_D07 M_D07
# -> unknown, with the inferred connection listed as candidate evidence
```

Future continuity results should update the source/topology specification and
record the actual physical board revision. Do not edit generated CSV/JSON maps
by hand or reinterpret an unknown relationship as a confirmed open circuit.

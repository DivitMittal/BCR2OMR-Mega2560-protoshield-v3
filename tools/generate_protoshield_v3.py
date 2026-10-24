"""Regenerate the legacy, UNVERIFIED ProtoShield geometry sketch.

This is a diagnostic artifact, not a physical hole map. Its 24x8 extent,
origin, drill, pad sizes and ICSP positions have no measurement provenance.
Do not use it for component placement or assembly. See the audit report.
"""

import argparse
from pathlib import Path


OUT = Path(__file__).parents[1] / "hardware" / "BCR2OMR Mega2560 Circuit" / "ProtoShield_V3.pretty" / "Mega_ProtoShield_V3.kicad_mod"

# Component-side coordinate system, mm.  (0, 0) is the top-left corner of the
# Only the nominal 106 x 56 mm envelope is manufacturer documented.
# All remaining constants below belong to the earlier unverified sketch.
# They have NOT been established by counting or measuring the reference image.
BOARD_W, BOARD_H = 106.0, 56.0
GRID_X0, GRID_Y0 = 28.0, 15.0
GRID_COLS, GRID_ROWS, PITCH = 24, 8, 2.54
PAD_DRILL, PAD_DIA = 1.0, 1.8


def fp_line(x1, y1, x2, y2, layer="F.Fab", width=0.25):
    return f'''  (fp_line (start {x1} {y1}) (end {x2} {y2})
    (stroke (width {width}) (type solid)) (fill none) (layer "{layer}"))'''


def pad(name, x, y, shape="circle"):
    return f'''  (pad "{name}" thru_hole {shape} (at {x:.2f} {y:.2f}) (size {PAD_DIA} {PAD_DIA})
    (drill {PAD_DRILL}) (layers "*.Cu" "*.Mask"))'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-unverified", action="store_true",
                        help="explicitly regenerate the diagnostic sketch")
    args = parser.parse_args()
    if not args.allow_unverified:
        parser.error("geometry is unverified; use --allow-unverified only to reproduce the diagnostic sketch")
    lines = [
        '(footprint "Mega_ProtoShield_V3"',
        '  (version 20240108)',
        '  (generator "BCR2OMR tools/generate_protoshield_v3.py")',
        '  (layer "F.Cu")',
        '  (attr through_hole)',
        '  (fp_text reference "UNVERIFIED SKETCH" (at 53 2.5) (layer "F.SilkS")',
        '    (effects (font (size 1.5 1.5) (thickness 0.25))))',
        '  (fp_text value "NOT_FOR_ASSEMBLY" (at 53 53.5) (layer "F.Fab")',
        '    (effects (font (size 1 1) (thickness 0.15))))',
    ]
    # Board envelope: reference only, never a fabricated board outline.
    lines += [
        fp_line(0, 0, BOARD_W, 0, "F.SilkS"), fp_line(BOARD_W, 0, BOARD_W, BOARD_H, "F.SilkS"),
        fp_line(BOARD_W, BOARD_H, 0, BOARD_H, "F.SilkS"), fp_line(0, BOARD_H, 0, 0, "F.SilkS"),
        fp_line(GRID_X0 - 1.27, GRID_Y0 - 1.27, GRID_X0 + (GRID_COLS - 1) * PITCH + 1.27, GRID_Y0 - 1.27, "F.Fab", 0.15),
        fp_line(GRID_X0 + (GRID_COLS - 1) * PITCH + 1.27, GRID_Y0 - 1.27, GRID_X0 + (GRID_COLS - 1) * PITCH + 1.27, GRID_Y0 + (GRID_ROWS - 1) * PITCH + 1.27, "F.Fab", 0.15),
        fp_line(GRID_X0 + (GRID_COLS - 1) * PITCH + 1.27, GRID_Y0 + (GRID_ROWS - 1) * PITCH + 1.27, GRID_X0 - 1.27, GRID_Y0 + (GRID_ROWS - 1) * PITCH + 1.27, "F.Fab", 0.15),
        fp_line(GRID_X0 - 1.27, GRID_Y0 + (GRID_ROWS - 1) * PITCH + 1.27, GRID_X0 - 1.27, GRID_Y0 - 1.27, "F.Fab", 0.15),
    ]
    lines.append('  (fp_text user "HOLE LOCATIONS AND CONNECTIVITY UNVERIFIED" (at 57.21 36.5) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))')
    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            lines.append(pad(f"H_R{row + 1:02d}_C{col + 1:02d}", GRID_X0 + col * PITCH, GRID_Y0 + row * PITCH))
    # The existence of ICSP is documented; these coordinates and numbering
    # are unverified and must not be interpreted as a physical pinout.
    for row in range(2):
        for col in range(3):
            lines.append(pad(f"ICSP_{row * 3 + col + 1}", 7.0 + col * PITCH, 7.0 + row * PITCH, "rect" if row == 0 and col == 0 else "circle"))
    lines.append(')')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

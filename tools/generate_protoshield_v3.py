"""Generate a photo-derived KS0005 footprint and physical assembly maps.

Edit hardware/protoshield-v3/ks0005.json and rerun. No third-party dependencies.
Never edits the BCR2OMR circuit board or schematic. Unknown is not isolated.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "hardware/protoshield-v3"
LIBRARY = ROOT / "hardware/BCR2OMR Mega2560 Circuit/ProtoShield_V3.pretty"


def inventory(spec):
    pitch, holes = spec["pitch_mm"], []

    def add(name, x, y, role, signal=None, evidence="KS-FRONT;KS-PHOTO"):
        holes.append(dict(id=name, x_mm=round(x, 4), y_mm=round(y, 4),
                          role=role, signal=signal, evidence=evidence))

    for row, (first, last) in enumerate(spec["grid"]["populated_column_ranges"], 1):
        for column in range(first, last + 1):
            add(f"H_R{row:02d}_C{column:02d}", (column-1)*pitch, (row-1)*pitch, "proto")
    ax, ay = spec["registration"]["mega_reference_in_model_mm"]
    # Shared Mega contacts from the existing board; omit R3-only NC/IOREF and
    # extra SDA/SCL contacts, which are absent from the selected KS0005 photo.
    groups = [
        (123.876,49.2,["AREF","GND_TOP"]+[f"D{n:02d}" for n in range(13,7,-1)]),
        (145.72,49.2,[f"D{n:02d}" for n in range(7,-1,-1)]),
        (168.58,49.2,[f"D{n:02d}" for n in range(14,22)]),
        (133.02,97.46,["RESET","3V3","5V","GND_1","GND_2","VIN"]),
        (150.8,97.46,[f"A{n:02d}" for n in range(8)]),
        (173.66,97.46,[f"A{n:02d}" for n in range(8,16)]),
    ]
    for x, y, signals in groups:
        for i, signal in enumerate(signals):
            add("M_"+signal, ax+x-193.98+i*pitch, ay+y-49.2, "mega_header",
                "GND" if signal.startswith("GND") else signal,
                "existing Mega contact pattern; KS-PINOUT")
            ox,oy = spec["socket_rows"]["offset_from_mega_contact_mm"]
            add("F_"+signal, ax+x-193.98+i*pitch+ox, ay+y-49.2+oy, "socket_header",
                "GND" if signal.startswith("GND") else signal,
                "KS-PHOTO parallel-row construction; concealed drill and offset inferred")
    for prefix, rows, col_offset, role in (("M",18,0,"mega_header"),("B",20,2,"breakout")):
        for row in range(rows):
            for col in range(2):
                signal = "5V" if row in (0,19) else "GND" if row in (17,18) else f"D{22+2*(row-1)+col:02d}"
                add(f"{prefix}_RIGHT_R{row+1:02d}_C{col+1}", ax+(col+col_offset)*pitch,
                    ay+row*pitch, role, signal, "existing J7 pattern; KS-PINOUT")
    ix, iy = spec["icsp"]["top_left_mm"]
    for row, signals in enumerate(spec["icsp"]["signals"]):
        for col, signal in enumerate(signals):
            add(f"ICSP_R{row+1}_C{col+1}", ix+col*pitch, iy+row*pitch, "icsp", signal,
                "KS-PINOUT; position estimated")
    smd = spec["smd28"]
    for i in range(14):
        for number, y in ((i+1,smd["lower_y_mm"]),(28-i,smd["upper_y_mm"])):
            add(f"SMD_{number:02d}", smd["left_mm"]+i*smd["pitch_mm"], y, "smd",
                evidence="KS-PINOUT; land geometry estimated")
    return holes


def connectivity(holes):
    signals = {}
    for h in holes:
        if h["signal"] and h["role"] != "socket_header":
            signals.setdefault(h["signal"], []).append(h["id"])
    groups = [dict(id="SIGNAL_"+signal, members=members, state="documented_connected",
                   evidence="KS-PINOUT signal labels; continuity not measured")
              for signal, members in sorted(signals.items())]
    fanout_candidates = []
    for pin in range(1,29):
        if pin <= 14:
            row, column = (11 if pin%2 else 12), (pin+1)//2
        else:
            row, column = (3 if pin%2 else 4), (30-pin)//2
        fanout_candidates.append(dict(id=f"FANOUT_{pin:02d}",
                           members=[f"SMD_{pin:02d}",f"H_R{row:02d}_C{column:02d}"],
                           state="inferred_connected", evidence="KS-PINOUT documents the pin sequence; association with these exact row/column IDs is inferred, not continuity verified"))
    inferred = [dict(id="SOCKET_"+h["id"][2:],members=[h["id"],"M_"+h["id"][2:]],
                     state="inferred_connected",evidence="parallel socket row construction; not established by a trace-readable image")
                for h in holes if h["role"] == "socket_header"]
    inferred += fanout_candidates
    return dict(default_relation="unknown", confirmed_isolated_pads=[], groups=groups,inferred_groups=inferred,
                group_state_definition="documented intended connection; not physically continuity verified",
                unresolved=["remaining proto-pad copper groups", "hidden supply copper paths",
                            "LED resistor values and terminal topology", "reset switch solder terminals"])


def line(a, b, layer, width=0.15):
    return f'  (fp_line (start {a[0]:.4f} {a[1]:.4f}) (end {b[0]:.4f} {b[1]:.4f}) (stroke (width {width}) (type solid)) (layer "{layer}"))'


def footprint(spec, holes):
    lines = ['(footprint "Mega_ProtoShield_V3" (version 20240108) (generator "pcbnew")',
             '  (layer "F.Cu") (attr board_only exclude_from_pos_files exclude_from_bom)',
             '  (descr "KS0005 reference reconstruction; hardware/protoshield-v3/ks0005.json records uncertainties.")',
             '  (fp_text reference "SUBSTRATE" (at 50 45) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
             '  (fp_text value "KS0005_REFERENCE_RECONSTRUCTION" (at 50 46.3) (layer "Dwgs.User") (effects (font (size 0.9 0.9) (thickness 0.15))))']
    polygon = spec["outline"]["polygon_mm"]
    for a, b in zip(polygon, polygon[1:]+polygon[:1]):
        lines.append(line(a,b,"Edge.Cuts",0.05))
    geometry = spec["assumed_pad_geometry"]
    for h in holes:
        x,y = h["x_mm"],h["y_mm"]
        if h["role"] == "smd":
            w,height = geometry["smd_size_mm"]
            lines.append(f'  (pad "{h["id"]}" smd rect (at {x} {y}) (size {w} {height}) (layers "F.Cu" "F.Paste" "F.Mask"))')
        else:
            prefix = "proto" if h["role"] == "proto" else "header"
            diameter,drill = geometry[prefix+"_diameter_mm"],geometry[prefix+"_drill_mm"]
            lines.append(f'  (pad "{h["id"]}" thru_hole circle (at {x} {y}) (size {diameter} {diameter}) (drill {drill}) (layers "*.Cu" "*.Mask"))')
    for obstruction in spec["obstructions"]:
        x1,y1,x2,y2 = obstruction["rectangle_mm"]
        vertices = [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
        for a,b in zip(vertices,vertices[1:]+vertices[:1]):
            lines.append(line(a,b,"F.Fab"))
        lines.append(f'  (fp_text user "{obstruction["id"]}" (at {(x1+x2)/2:.3f} {(y1+y2)/2:.3f}) (layer "Dwgs.User") (effects (font (size 0.7 0.7) (thickness 0.12))))')
        points = " ".join(f"(xy {x} {y})" for x,y in vertices)
        lines.append(f'''  (zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (hatch edge 0.5)
    (keepout (tracks not_allowed) (vias not_allowed) (pads allowed) (copperpour not_allowed) (footprints not_allowed))
    (polygon (pts {points})))''')
    for row in range(1,15):
        lines.append(f'  (fp_text user "R{row:02d}" (at 82 {(row-1)*2.54:.3f}) (layer "Dwgs.User") (effects (font (size 0.65 0.65) (thickness 0.1))))')
    for col in (1,8,16,24,32):
        lines.append(f'  (fp_text user "C{col:02d}" (at {(col-1)*2.54:.3f} -1.3) (layer "Dwgs.User") (effects (font (size 0.65 0.65) (thickness 0.1))))')
    return "\n".join(lines+["", ")"]) + "\n"


def main():
    spec = json.loads((DATA/"ks0005.json").read_text(encoding="utf-8"))
    holes = inventory(spec)
    assert len({h["id"] for h in holes}) == len(holes)
    assert sum(h["role"] == "proto" for h in holes) == 316
    assert len({(h["x_mm"],h["y_mm"]) for h in holes}) == len(holes)
    LIBRARY.mkdir(parents=True,exist_ok=True)
    (LIBRARY/"Mega_ProtoShield_V3.kicad_mod").write_text(footprint(spec,holes),encoding="utf-8")
    for name,content in (("holes",holes),("connectivity",connectivity(holes))):
        (DATA/(name+".json")).write_text(json.dumps(content,indent=2)+"\n",encoding="utf-8")
    with (DATA/"holes.csv").open("w",encoding="utf-8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=["id","x_mm","y_mm","role","signal","evidence"])
        writer.writeheader()
        writer.writerows(holes)
    print(f"Generated {len(holes)} pads: 316 proto, 82 Mega, 46 socket, 40 breakout, 6 ICSP, 28 SMD")


if __name__ == "__main__":
    main()

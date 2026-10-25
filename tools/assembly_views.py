"""Portable SVG views of assembly placement and optional wire overlays.

No external dependencies. Top views use component-side coordinates. Bottom
views mirror geometry horizontally and keep text upright for actual soldering.
"""
import html
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"
ASSETS=ROOT/"docs/assembly-views"
ASSETS.mkdir(parents=True,exist_ok=True)
placement=json.loads((DATA/"placement.json").read_text())
substrate=json.loads((ROOT/"hardware/protoshield-v3/ks0005.json").read_text())
holes=json.loads((ROOT/"hardware/protoshield-v3/holes.json").read_text())
spec=json.loads((DATA/"placement-spec.json").read_text())
colors={k:v["color"] for k,v in spec["domains"].items()}
colors.update(isolation_boundary="#5e417d",external_connector="#37474f")


def view(filename,title,bottom=False,wires=(),crossings=()):
    def point(p):return (97.8-p[0],p[1]) if bottom else p
    def poly(points):return " ".join(f"{x:.3f},{y:.3f}" for x,y in map(point,points))
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-11 -21 126 87" width="1764" height="1218">',
           '<rect x="-11" y="-21" width="126" height="87" fill="white"/>',
           '<g font-family="sans-serif" fill="#263238">',
           f'<text x="-5" y="-16" font-size="2.2">{html.escape(title)}</text>',
           '<text x="-5" y="-12.5" font-size="1.3">CONDITIONAL DRAFT — verify factory copper and physical fit before soldering</text>',
           f'<polygon points="{poly(substrate["outline"]["polygon_mm"])}" fill="#f1f5f0" stroke="#435847" stroke-width="0.2"/>']
    for obstruction in substrate["obstructions"]:
        x1,y1,x2,y2=obstruction["rectangle_mm"]
        parts.append(f'<polygon points="{poly([(x1,y1),(x2,y1),(x2,y2),(x1,y2)])}" fill="#efdddd" stroke="#ac7b7b" stroke-dasharray="0.8 0.5" stroke-width="0.1"/>')
    for h in holes:
        if h["role"]=="smd":continue
        x,y=point((h["x_mm"],h["y_mm"]))
        parts.append(f'<circle cx="{x}" cy="{y}" r="0.5" fill="none" stroke="#c4cec4" stroke-width="0.15"><title>{h["id"]}</title></circle>')
    for component in placement["components"]:
        x1,y1,x2,y2=component["bbox_mm"];color=colors[component["domain"]]
        parts.append(f'<polygon points="{poly([(x1,y1),(x2,y1),(x2,y2),(x1,y2)])}" fill="{color}" fill-opacity="0.08" stroke="{color}" stroke-width="0.18"/>')
        tx,ty=point(((x1+x2)/2,y1-0.5))
        label=component["reference"]+" "+component["value"]
        parts.append(f'<text x="{tx}" y="{ty}" text-anchor="middle" font-size="1.1" fill="{color}">{html.escape(label)}</text>')
        for pin,p in component["pads"].items():
            x,y=point(p);detail=html.escape(component["reference"]+":"+pin+" / "+component["holes"][pin])
            parts.append(f'<circle cx="{x}" cy="{y}" r="0.72" fill="white" stroke="{color}" stroke-width="0.28"><title>{detail}</title></circle>')
            parts.append(f'<text x="{x}" y="{y+0.28}" text-anchor="middle" font-size="0.8">{pin}</text>')
    for wire in wires:
        color="#d23b27" if wire["kind"]=="soldered_lead_bridge" else colors.get(wire["domain"],"#6d5196")
        width=.5 if wire["kind"]=="soldered_lead_bridge" else .28
        desc=html.escape(f'{wire["id"]} {wire["net"]}: {wire["from"]["id"]} ({wire["from"]["hole"]}) to {wire["to"]["id"]} ({wire["to"]["hole"]})')
        parts.append(f'<polyline points="{poly(wire["path_mm"])}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"><title>{desc}</title></polyline>')
        p=wire["path_mm"][len(wire["path_mm"])//2];x,y=point(p)
        parts.append(f'<text x="{x+0.6}" y="{y-0.6}" font-size="0.85" fill="{color}" paint-order="stroke" stroke="white" stroke-width="0.35">{wire["id"]}</text>')
    visible={w['id'] for w in wires}
    for crossing in crossings:
        if crossing['over'] not in visible and crossing['under'] not in visible:continue
        x,y=point(crossing['position_component_side_mm'])
        desc=html.escape(f"{crossing['id']}: {crossing['over']} OVER {crossing['under']}; insulation retained, no junction")
        parts.append(f'<circle cx="{x}" cy="{y}" r="0.65" fill="none" stroke="#cb2828" stroke-width="0.14"><title>{desc}</title></circle>')
        parts.append(f'<text x="{x+0.8}" y="{y+1.1}" font-size="0.85" fill="#b32323" paint-order="stroke" stroke="white" stroke-width="0.35">{crossing["id"]}</text>')
    for row in range(1,15):
        x,y=point((82,(row-1)*2.54));parts.append(f'<text x="{x}" y="{y+0.3}" font-size="0.85">R{row:02d}</text>')
    for col in (1,8,16,24,32):
        x,y=point(((col-1)*2.54,35.5));parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="0.85">C{col:02d}</text>')
    for i,text in enumerate([
        "BOTTOM solder-side view; geometry mirrored, hole IDs retain the component-side naming." if bottom else "TOP component-side view; H_R01_C01 is the coordinate origin, row numbers increase downward.",
        "Blue: Arduino  •  Brown: Kern  •  Purple: Cognex/24 V or optocoupler boundary  •  Grey: J8.",
        "Red paths: short soldered lead bridges. Other paths: insulated jumpers. Crossings are not junctions.",
        "Bodies are courtyard envelopes. Q2 requires 2.54 mm formed leads. Hover over pads/wires for IDs.",
    ]):parts.append(f'<text x="-5" y="{52+i*2.7}" font-size="1.15">{html.escape(text)}</text>')
    parts.append('</g></svg>')
    (ASSETS/filename).write_text("\n".join(parts)+"\n",encoding="utf-8")


view("placement-top.svg","BCR2OMR — component placement")
view("placement-bottom.svg","BCR2OMR — solder-side terminal map",bottom=True)
if (DATA/"wiring.json").exists():
    wiring=json.loads((DATA/"wiring.json").read_text())
    view("wiring-bottom.svg","BCR2OMR — assembly wiring, solder side",True,wiring["connections"],wiring['crossings'])
    view("wiring-top-projection.svg","BCR2OMR — solder-side wiring projected from top",False,wiring["connections"],wiring['crossings'])
    if (DATA/'crossover-baseline.json').exists():
        baseline=json.loads((DATA/'crossover-baseline.json').read_text())
        view('wiring-bottom-before.svg','BEFORE optimization — 23 crossover baseline',True,baseline['connections'],baseline['crossings'])
    index_lines=["# Individual solder-side net views", "", "Geometry is mirrored for the solder side. Hole IDs remain in the component-side naming convention.", "", "| Net | Connections | View |", "| --- | --- | --- |"]
    for index,net in enumerate(sorted({w["net"] for w in wiring["connections"]}),1):
        view(f"net-{index:02d}-bottom.svg",f"Net {index:02d}: {net}",True,[w for w in wiring["connections"] if w["net"]==net],wiring['crossings'])
        ids=", ".join(w["id"] for w in wiring["connections"] if w["net"]==net)
        index_lines.append(f"| `{net}` | {ids} | [Open net {index:02d}](net-{index:02d}-bottom.svg) |")
    (ASSETS/"net-index.md").write_text("\n".join(index_lines)+"\n",encoding="utf-8")
print(ASSETS)

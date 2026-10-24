"""Generate an annotated vector assembly-reference view from the substrate maps."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "hardware/protoshield-v3"
spec = json.loads((DATA/"ks0005.json").read_text())
holes = json.loads((DATA/"holes.json").read_text())
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -18 125 80" width="1500" height="960">',
         '<rect x="-10" y="-18" width="125" height="80" fill="white"/>',
         '<g font-family="sans-serif" fill="#263238">',
         '<text x="-4" y="-14" font-size="2.4">KS0005 Mega ProtoShield V3 — component side</text>',
         '<text x="-4" y="-11" font-size="1.25">Reference reconstruction • 106 × 56 mm nominal • verify before assembly</text>']
outline = " ".join(f"{x},{y}" for x,y in spec["outline"]["polygon_mm"])
parts.append(f'<polygon points="{outline}" fill="#f2f7f2" stroke="#283c30" stroke-width="0.2"/>')
for obstruction in spec["obstructions"]:
    x1,y1,x2,y2 = obstruction["rectangle_mm"]
    parts.append(f'<rect x="{x1}" y="{y1}" width="{x2-x1}" height="{y2-y1}" fill="#ffddd3" fill-opacity="0.6" stroke="#a95837" stroke-width="0.15" stroke-dasharray="0.7 0.4"><title>{html.escape(obstruction["kind"])}</title></rect>')
    parts.append(f'<text x="{(x1+x2)/2}" y="{(y1+y2)/2}" text-anchor="middle" font-size="0.85">{obstruction["id"]}</text>')
colors = dict(proto="#376453",mega_header="#185ca1",socket_header="#3583c5",breakout="#9c5d09",icsp="#8340a6",smd="#425b68")
for hole in holes:
    x,y = hole["x_mm"],hole["y_mm"]
    tooltip = html.escape(f'{hole["id"]}: ({x}, {y}) mm; {hole["signal"] or "connectivity unknown"}')
    if hole["role"] == "smd":
        parts.append(f'<rect x="{x-0.325}" y="{y-1.1}" width="0.65" height="2.2" fill="{colors["smd"]}"><title>{tooltip}</title></rect>')
    else:
        parts.append(f'<circle cx="{x}" cy="{y}" r="0.72" fill="none" stroke="{colors[hole["role"]]}" stroke-width="0.25"><title>{tooltip}</title></circle>')
for row in range(1,15):
    parts.append(f'<text x="82" y="{(row-1)*2.54+0.3}" font-size="0.85">R{row:02d}</text>')
for col in range(1,33):
    parts.append(f'<text x="{(col-1)*2.54}" y="35.4" text-anchor="middle" font-size="0.8">{col:02d}</text>')
for i,text in enumerate([
    "Origin H_R01_C01 = (0,0); +X right, +Y down. Pitch 2.54 mm. Hover over pads for IDs.",
    "Green: general holes • Blue: Mega contacts • Brown: outer breakouts • Purple: ICSP.",
    "Dashed red: reserved/fixed access zones. Dimensions of bodies, drills and SMD lands are estimates.",
    "Factory copper groups: consult connectivity.json. No-net pads do not imply physical isolation.",
]):
    parts.append(f'<text x="-4" y="{51+i*2.4}" font-size="1.2">{html.escape(text)}</text>')
parts.append('</g></svg>')
out = ROOT / "docs/assets/protoshield-v3-layout.svg"
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text("\n".join(parts)+"\n",encoding="utf-8")
print(out)

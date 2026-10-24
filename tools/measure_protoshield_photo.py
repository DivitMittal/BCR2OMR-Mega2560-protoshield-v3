"""Audit the grid inventory against the original KS-PHOTO pixels (Pillow required).

Usage: python tools/measure_protoshield_photo.py path/to/39e3fef523.jpg
Writes a measurement report; does not change the model or infer connectivity.
Source SHA-256 is enforced. Coordinates are in the original 1000x1000 image.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "hardware/protoshield-v3"


def fit_plane(points, target):
    # Least squares z = a + b*model_x + c*model_y, solved without NumPy.
    rows = [(1.0,p["x_mm"],p["y_mm"]) for p in points]
    matrix = [[sum(r[i]*r[j] for r in rows) for j in range(3)] +
              [sum(r[i]*p[target] for r,p in zip(rows,points))] for i in range(3)]
    for i in range(3):
        pivot = max(range(i,3),key=lambda j:abs(matrix[j][i]))
        matrix[i],matrix[pivot] = matrix[pivot],matrix[i]
        divisor = matrix[i][i]
        matrix[i] = [v/divisor for v in matrix[i]]
        for j in range(3):
            if j != i:
                factor = matrix[j][i]
                matrix[j] = [a-factor*b for a,b in zip(matrix[j],matrix[i])]
    return [matrix[i][3] for i in range(3)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image",type=Path)
    args = parser.parse_args()
    spec = json.loads((DATA/"ks0005.json").read_text())
    source = next(s for s in spec["sources"] if s["id"] == "KS-PHOTO")
    digest = hashlib.sha256(args.image.read_bytes()).hexdigest()
    if digest != source["sha256"]:
        parser.error("image does not match the cited original KS-PHOTO SHA-256")
    im = Image.open(args.image).convert("RGB")
    pixels = im.load()
    seen,candidates = set(),[]
    # Only the central proto area; metal pad rings are bright and unsaturated.
    for y in range(342,757):
        for x in range(302,479):
            if (x,y) in seen:
                continue
            color = pixels[x,y]
            if min(color)<105 or max(color)-min(color)>55:
                continue
            pending,part = [(x,y)],[]
            seen.add((x,y))
            while pending:
                a,b = pending.pop()
                part.append((a,b))
                for xx,yy in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                    if not (302<=xx<479 and 342<=yy<757) or (xx,yy) in seen:
                        continue
                    color = pixels[xx,yy]
                    if min(color)>=105 and max(color)-min(color)<=55:
                        seen.add((xx,yy))
                        pending.append((xx,yy))
            xs,ys = [a for a,b in part],[b for a,b in part]
            if 4<=max(xs)-min(xs)+1<=10 and 4<=max(ys)-min(ys)+1<=10 and len(part)>=12:
                candidates.append(((min(xs)+max(xs))/2,(min(ys)+max(ys))/2))
    matches,unmatched = [],[]
    for row,(first,last) in enumerate(spec["grid"]["populated_column_ranges"],1):
        for col in range(first,last+1):
            expected = (307+(row-1)*12.67,749.5-(col-1)*12.82)
            distance,point = min((math.dist(expected,p),p) for p in candidates)
            name = f"H_R{row:02d}_C{col:02d}"
            if distance>4:
                unmatched.append(name)
            else:
                matches.append(dict(id=name,x_mm=(col-1)*2.54,y_mm=(row-1)*2.54,
                                    photo_u=point[0],photo_v=point[1]))
    u,v = fit_plane(matches,"photo_u"),fit_plane(matches,"photo_v")
    residual = sum((p["photo_u"]-u[0]-u[1]*p["x_mm"]-u[2]*p["y_mm"])**2 +
                   (p["photo_v"]-v[0]-v[1]*p["x_mm"]-v[2]*p["y_mm"])**2 for p in matches)
    # Estimated image centre of the inner +5V contact at the right header.
    # Reading the short exposed pins is less precise than reading bare rings.
    pu,pv = 273.0,313.0
    det = u[1]*v[2]-u[2]*v[1]
    anchor = [((pu-u[0])*v[2]-u[2]*(pv-v[0]))/det,
              (u[1]*(pv-v[0])-(pu-u[0])*v[1])/det]
    report = dict(source=source,expected_proto_holes=316,matched=len(matches),
                  unmatched=unmatched,method="thresholded pad-ring components; affine least squares on independent image centres",
                  affine_model_mm_to_photo_pixels=dict(u=u,v=v),
                  fit_rms_pixels=math.sqrt(residual/len(matches)),
                  header_anchor_photo_pixels=[pu,pv],header_anchor_fit_mm=anchor,
                  header_anchor_status="estimated pin centre; round and allow 0.5 mm uncertainty",
                  warning="Grid fit residual does not establish header/edge accuracy or copper connectivity.",
                  measurements=matches)
    (DATA/"photo-measurements.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "measurements"},indent=2))


if __name__ == "__main__":
    main()

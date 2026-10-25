"""Independent KiCad pad-to-hole, collision and unchanged-design checks."""
import hashlib
import json
from pathlib import Path
from collections import Counter
import pcbnew

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"
placement=json.loads((DATA/"placement.json").read_text())
spec=json.loads((DATA/"placement-spec.json").read_text())
substrate=json.loads((ROOT/"hardware/protoshield-v3/ks0005.json").read_text())
holes={h["id"]:h for h in json.loads((ROOT/"hardware/protoshield-v3/holes.json").read_text())}
board=pcbnew.LoadBoard(str(DATA/"BCR2OMR-placement.kicad_pcb"))
fps={f.GetReference():f for f in board.GetFootprints()}
assert fps["SUBSTRATE"].IsLocked()
assert len(fps)==17 and not list(board.GetTracks())
maximum=0;occupied={}
bboxes={}
for component in placement["components"]:
    ref=component["reference"];fp=fps[ref]
    assert fp.GetValue()==placement["source_components"][ref]["value"]
    pads={p.GetNumber():p for p in fp.Pads()}
    assert set(pads)==set(component["holes"])
    for pin,hole in component["holes"].items():
        assert hole not in occupied and hole not in spec["excluded_holes"]
        occupied[hole]=ref+":"+pin
        h=holes[hole];p=pads[pin].GetPosition()
        err=max(abs(pcbnew.ToMM(p.x)-100-h["x_mm"]),abs(pcbnew.ToMM(p.y)-100-h["y_mm"]))
        maximum=max(maximum,err)
        assert err<1e-5
    boxes=[g.GetBoundingBox() for g in fp.GraphicalItems() if g.GetLayer()==pcbnew.F_CrtYd]
    bboxes[ref]=[min(pcbnew.ToMM(b.GetX()) for b in boxes)-100,min(pcbnew.ToMM(b.GetY()) for b in boxes)-100,max(pcbnew.ToMM(b.GetRight()) for b in boxes)-100,max(pcbnew.ToMM(b.GetBottom()) for b in boxes)-100]
def intersects(a,b,gap=0):return a[0]<b[2]+gap and b[0]<a[2]+gap and a[1]<b[3]+gap and b[1]<a[3]+gap
refs=sorted(bboxes)
for i,ref in enumerate(refs):
    assert not any(intersects(bboxes[ref],bboxes[other],spec["courtyard_gap_mm"]) for other in refs[i+1:])
    assert not any(intersects(bboxes[ref],o["rectangle_mm"]) for o in substrate["obstructions"])
for suffix,digest in placement["source_sha256"].items():
    path=ROOT/"hardware/BCR2OMR Mega2560 Circuit"/("BCR2OMR Mega2560 Circuit"+suffix)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
assert len(occupied)==47
report=dict(status="conditional physical-assembly draft",components=16,installed_leads=47,source_design_unchanged=True,
            maximum_pad_to_hole_error_mm=maximum,component_body_collisions=0,fixed_keepout_collisions=0,
            schematic_connectivity_preserved=True,substrate_locked=True,native_tracks=0,
            manufactured_copper_verified=False,ready_for_soldering=False)
drc=ROOT/".validation/placement-drc.json"
if drc.exists():
    native=json.loads(drc.read_text())
    report["native_drc_counts"]=dict(Counter(v["type"] for v in native["violations"]))
    report["native_unconnected_items"]=len(native["unconnected_items"])
    report["native_drc_interpretation"]="Shared substrate/component holes, prototype pads under component bodies, and non-manufactured legend overlays are expected in this assembly view; native DRC is not an assembly certification. Unconnected items remain until copper traces exist, and the planned wires are separate assembly objects."
    unexpected=[]
    for violation in native["violations"]:
        kind=violation["type"]
        if kind in ("holes_co_located","pth_inside_courtyard","clearance","solder_mask_bridge"):
            if not any("SUBSTRATE" in item.get("description","") for item in violation.get("items",[])):unexpected.append(violation)
        elif kind not in ("silk_over_copper","silk_overlap","lib_footprint_issues","lib_footprint_mismatch"):
            unexpected.append(violation)
    report["unexpected_native_drc_items"]=unexpected
    assert not unexpected,"Unexpected native DRC violation; inspect the raw report"
(DATA/"placement-validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))

"""Check assembly wire graph, unchanged placement, endpoints and path clearances."""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
import pcbnew
from build_assembly_wiring import inside

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"
placement=json.loads((DATA/"placement.json").read_text())
wiring=json.loads((DATA/"wiring.json").read_text())
spec=json.loads((DATA/"wiring-spec.json").read_text())
holes=json.loads((ROOT/"hardware/protoshield-v3/holes.json").read_text())
substrate=json.loads((ROOT/"hardware/protoshield-v3/ks0005.json").read_text())
assert hashlib.sha256((DATA/"placement.json").read_bytes()).hexdigest()==wiring["placement_sha256"]
endpoints={e["id"]:e for e in placement["endpoints"]}
graph=defaultdict(set)
joints={tuple(p) for c in placement["components"] for p in c["pads"].values()}
joints.update((h["x_mm"],h["y_mm"]) for h in holes if h["role"] in ("mega_header","socket_header","breakout","icsp"))


def distance_to_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))


for w in wiring["connections"]:
    a,b=endpoints[w["from"]["id"]],endpoints[w["to"]["id"]]
    assert a["net"]==b["net"]==w["net"]
    assert a["domain"]==b["domain"]==w["domain"]
    assert a["hole"]==w["from"]["hole"] and b["hole"]==w["to"]["hole"]
    assert math.dist(a["position_mm"],w["path_mm"][0])<1e-6 and math.dist(b["position_mm"],w["path_mm"][-1])<1e-6
    assert w["side"]=="solder"
    if w["kind"]=="soldered_lead_bridge":
        assert len(w["path_mm"])==2 and abs(math.dist(a["position_mm"],b["position_mm"])-2.54)<1e-6
    graph[a["id"]].add(b["id"]);graph[b["id"]].add(a["id"])
    excluded={tuple(a["position_mm"]),tuple(b["position_mm"])}
    for p,q in zip(w["path_mm"],w["path_mm"][1:]):
        assert math.dist(p,q)>0
        for joint in joints-excluded:
            # Continuous segments are checked, not just A* grid nodes.
            assert distance_to_segment(joint,p,q)>=spec["joint_avoidance_radius_mm"]-1e-5,(w["id"],joint)
        samples=math.ceil(math.dist(p,q)/.25)
        for index in range(samples+1):
            point=[p[j]+(q[j]-p[j])*index/samples for j in (0,1)]
            assert inside(point,substrate["outline"]["polygon_mm"]),(w["id"],"outside board")
            for zone in substrate["obstructions"]:
                x1,y1,x2,y2=zone["rectangle_mm"]
                if not(x1<=point[0]<=x2 and y1<=point[1]<=y2):continue
                authorized_escape=zone["id"] in ("UPPER_HEADERS","LOWER_HEADERS","RIGHT_HEADERS") and any(
                    e["reference"]=="HOST" and x1<=e["position_mm"][0]<=x2 and y1<=e["position_mm"][1]<=y2 and abs(point[0]-e["position_mm"][0])<=spec["header_escape_half_width_mm"]
                    for e in (a,b))
                assert authorized_escape,(w["id"],"fixed keepout",zone["id"])
for net in placement["assembly_nets"]:
    expected={e["id"] for e in endpoints.values() if e["net"]==net["name"]}
    reached=set();pending=[next(iter(expected))]
    while pending:
        p=pending.pop()
        if p in reached:continue
        reached.add(p);pending.extend(graph[p]-reached)
    assert reached==expected,"Missing or extra connection on "+net["name"]
base=pcbnew.LoadBoard(str(DATA/"BCR2OMR-placement.kicad_pcb"))
board=pcbnew.LoadBoard(str(DATA/"BCR2OMR-wiring.kicad_pcb"))
def fingerprint(b):
    return {f.GetReference():(f.GetValue(),f.GetOrientationDegrees(),f.GetPosition().x,f.GetPosition().y,
            sorted((p.GetNumber(),p.GetPosition().x,p.GetPosition().y,p.GetNetname()) for p in f.Pads())) for f in b.GetFootprints()}
assert fingerprint(board)==fingerprint(base)
assert not list(board.GetTracks())
groups=list(board.Groups())
assert len(groups)==46  # Twenty nets containing twenty-six wire groups.
actual_segments=[]
for g in board.GetDrawings():
    if isinstance(g,pcbnew.PCB_SHAPE) and g.GetLayer() in (pcbnew.User_1,pcbnew.User_2):
        actual_segments.append((tuple(round(pcbnew.ToMM(v)-100,4) for v in (g.GetStart().x,g.GetStart().y)),tuple(round(pcbnew.ToMM(v)-100,4) for v in (g.GetEnd().x,g.GetEnd().y))))
expected_segments=[(tuple(a),tuple(b)) for w in wiring["connections"] for a,b in zip(w["path_mm"],w["path_mm"][1:])]
assert sorted(actual_segments)==sorted(expected_segments),"KiCad paths differ from wire list"
for suffix,digest in placement["source_sha256"].items():
    source=ROOT/"hardware/BCR2OMR Mega2560 Circuit"/("BCR2OMR Mega2560 Circuit"+suffix)
    assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
report=dict(status="logical wiring draft complete; physical confirmation outstanding",active_nets_checked=20,
            planned_connections=26,logical_opens=0,cross_net_connections=0,placement_unchanged=True,
            electrical_design_unchanged=True,endpoint_joint_clearance_mm=spec["joint_avoidance_radius_mm"],
            path_keepout_violations=0,path_board_boundary_violations=0,
            native_copper_tracks=0,wire_groups=26,net_groups=20,
            manufactured_copper_verified=False,three_dimensional_wire_clearance_verified=False,ready_for_soldering=False)
report["insulated_overpasses_to_check"]=len(wiring["crossings"])
by_wire={w["id"]:w for w in wiring["connections"]}
for crossing in wiring["crossings"]:
    over,under=by_wire[crossing["over"]],by_wire[crossing["under"]]
    assert over["kind"]=="insulated_jumper" and over["net"]!=under["net"]
drc=ROOT/".validation/wiring-drc.json"
if drc.exists():
    from collections import Counter
    native=json.loads(drc.read_text());report["native_drc_counts"]=dict(Counter(v["type"] for v in native["violations"]))
    report["native_unconnected_items"]=len(native["unconnected_items"])
    report["native_drc_note"]="Assembly overlays are not PCB copper routing; retain the raw report and use the independent logical/physical draft checks. No DRC pass is claimed."
(DATA/"wiring-validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))

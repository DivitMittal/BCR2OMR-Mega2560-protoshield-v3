"""Plan solder-side insulated jumpers and short lead bridges, not PCB traces.

Requires KiCad's bundled Python. Leaves the placement-only board untouched.
"""
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
from collections import Counter,defaultdict

import pcbnew
from build_assembly_placement import save_board_stable,stable

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"


def inside(p,polygon):
    x,y=p;result=False
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:result=not result
    return result


def mst(endpoints):
    waiting=sorted(endpoints,key=lambda e:e["id"]);connected=[waiting.pop(0)];edges=[]
    while waiting:
        _,_,_,a,index=min((math.dist(a["position_mm"],b["position_mm"]),a["id"],b["id"],a,i)
                          for a in connected for i,b in enumerate(waiting))
        b=waiting.pop(index);edges.append((a,b));connected.append(b)
    return edges


def compress(path):
    result=[]
    for p in path:
        if result and math.dist(p,result[-1])<1e-7:continue
        if len(result)>1:
            a,b=result[-2:]
            if abs((b[0]-a[0])*(p[1]-b[1])-(b[1]-a[1])*(p[0]-b[0]))<1e-7:
                result[-1]=p;continue
        result.append(p)
    return result


def main():
    spec=json.loads((DATA/"wiring-spec.json").read_text())
    placement=json.loads((DATA/"placement.json").read_text())
    substrate=json.loads((ROOT/"hardware/protoshield-v3/ks0005.json").read_text())
    holes=json.loads((ROOT/"hardware/protoshield-v3/holes.json").read_text())
    step=spec["grid_step_mm"];radius=spec["joint_avoidance_radius_mm"]
    def node(p):return (round(p[0]/step),round(p[1]/step))
    def point(n):return (round(n[0]*step,4),round(n[1]*step,4))
    def token(p):return (round(p[0],4),round(p[1],4))
    # Include all component solder joints, even unused J8 pins, plus fixed
    # connector contacts. Empty proto holes do not obstruct insulated wire.
    joints={token(p) for c in placement["components"] for p in c["pads"].values()}
    joints.update(token((h["x_mm"],h["y_mm"])) for h in holes if h["role"] in ("mega_header","socket_header","breakout","icsp"))
    blocked_by=defaultdict(set)
    for joint in sorted(joints):
        nx,ny=node(joint)
        extent=math.ceil(radius/step)+1
        for x in range(nx-extent,nx+extent+1):
            for y in range(ny-extent,ny+extent+1):
                if math.dist(point((x,y)),joint)<radius:blocked_by[(x,y)].add(joint)
    polygon=substrate["outline"]["polygon_mm"]
    xmin=math.floor(min(p[0] for p in polygon)/step);xmax=math.ceil(max(p[0] for p in polygon)/step)
    ymin=math.floor(min(p[1] for p in polygon)/step);ymax=math.ceil(max(p[1] for p in polygon)/step)
    base_blocked=set();zone_cells=defaultdict(list)
    for x in range(xmin,xmax+1):
        for y in range(ymin,ymax+1):
            n=(x,y);p=point(n)
            if not inside(p,polygon):base_blocked.add(n)
            for zone in substrate["obstructions"]:
                a,b,c,d=zone["rectangle_mm"]
                if a<=p[0]<=c and b<=p[1]<=d:zone_cells[n].append(zone)
    used=Counter()

    def route(a,b):
        start,goal=node(a["position_mm"]),node(b["position_mm"])
        allowed_joints={token(a["position_mm"]),token(b["position_mm"])}
        cache={}
        def allowed(n):
            if n in cache:return cache[n]
            if n in base_blocked or not(xmin<=n[0]<=xmax and ymin<=n[1]<=ymax):cache[n]=False;return False
            if blocked_by[n]-allowed_joints:cache[n]=False;return False
            for zone in zone_cells[n]:
                freed=False
                if zone["id"] in ("UPPER_HEADERS","LOWER_HEADERS","RIGHT_HEADERS"):
                    x1,y1,x2,y2=zone["rectangle_mm"]
                    for endpoint in (a,b):
                        ex,ey=endpoint["position_mm"]
                        if endpoint["reference"]=="HOST" and x1<=ex<=x2 and y1<=ey<=y2 and abs(point(n)[0]-ex)<=spec["header_escape_half_width_mm"]:
                            freed=True
                if not freed:cache[n]=False;return False
            cache[n]=True;return True
        if not allowed(start) or not allowed(goal):raise RuntimeError("Blocked termination: "+a["id"]+" / "+b["id"])
        initial=(start[0],start[1],4);distance={initial:0.0};previous={};queue=[(0.0,0.0,initial)];last=None
        directions=((1,0),(0,1),(-1,0),(0,-1))
        while queue:
            _,cost,state=heapq.heappop(queue)
            if cost>distance[state]+1e-9:continue
            x,y,direction=state
            if (x,y)==goal:last=state;break
            for d,(dx,dy) in enumerate(directions):
                n=(x+dx,y+dy)
                if not allowed(n):continue
                new=(n[0],n[1],d)
                penalty=0 if direction in (4,d) else spec["turn_penalty_mm"]
                value=cost+step+penalty+used[n]*spec["existing_wire_cell_penalty_mm"]
                if value+1e-9<distance.get(new,float("inf")):
                    distance[new]=value;previous[new]=state
                    heuristic=(abs(n[0]-goal[0])+abs(n[1]-goal[1]))*step
                    heapq.heappush(queue,(value+heuristic,value,new))
        if last is None:raise RuntimeError("No assembly path: "+a["id"]+" / "+b["id"])
        cells=[]
        while last!=initial:cells.append(last[:2]);last=previous[last]
        cells.append(start);cells.reverse()
        for n in cells:used[n]+=1
        return compress([tuple(a["position_mm"])]+[point(n) for n in cells]+[tuple(b["position_mm"])])

    connections=[]
    for net in sorted(placement["assembly_nets"],key=lambda n:n["name"]):
        endpoints=[e for e in placement["endpoints"] if e["net"]==net["name"]]
        for a,b in mst(endpoints):
            pa,pb=a["position_mm"],b["position_mm"]
            adjacent=abs(math.dist(pa,pb)-2.54)<1e-6 and (abs(pa[0]-pb[0])<1e-6 or abs(pa[1]-pb[1])<1e-6)
            bridge=adjacent and a["reference"]!="HOST" and b["reference"]!="HOST"
            wire_id=f"W{len(connections)+1:02d}"
            if wire_id in spec.get("path_overrides",{}):
                path=spec["path_overrides"][wire_id]
                if math.dist(path[0],pa)>1e-6 or math.dist(path[-1],pb)>1e-6:
                    raise RuntimeError("Path override changes termination: "+wire_id)
            else:
                path=[tuple(pa),tuple(pb)] if bridge else route(a,b)
            length=sum(math.dist(p,q) for p,q in zip(path,path[1:]))
            connections.append(dict(id=wire_id,net=net["name"],domain=net["domain"],
                                    kind="soldered_lead_bridge" if bridge else "insulated_jumper",side="solder",
                                    **{"from":a,"to":b},path_mm=path,path_length_mm=round(length,3),
                                    suggested_cut_length_mm=None if bridge else 5*math.ceil((length+spec["jumper_service_allowance_mm"])/5),
                                    termination_instruction="Continuity-check target holes first; solder only the named endpoints. Keep jumper insulation intact at all other contacts/crossings."))
    assert len(connections)==26
    # Different-net centreline crossings require insulated overpasses. Record
    # each one explicitly; never make an implicit electrical junction.
    crossings=[];seen_crossings=set()
    def det(a,b):return a[0]*b[1]-a[1]*b[0]
    for i,a in enumerate(connections):
        for b in connections[i+1:]:
            if a["net"]==b["net"]:continue
            for p,q in zip(a["path_mm"],a["path_mm"][1:]):
                r=(q[0]-p[0],q[1]-p[1])
                for u,v in zip(b["path_mm"],b["path_mm"][1:]):
                    s=(v[0]-u[0],v[1]-u[1]);den=det(r,s);off=(u[0]-p[0],u[1]-p[1])
                    if abs(den)<1e-8:
                        if abs(det(off,r))<1e-8:
                            k=0 if abs(r[0])>abs(r[1]) else 1
                            lo=max(min(p[k],q[k]),min(u[k],v[k]));hi=min(max(p[k],q[k]),max(u[k],v[k]))
                            if hi-lo>1e-6:raise RuntimeError("Overlapping different-net wire paths: "+a["id"]+" / "+b["id"])
                        continue
                    t,z=det(off,s)/den,det(off,r)/den
                    if not(-1e-6<=t<=1+1e-6 and -1e-6<=z<=1+1e-6):continue
                    position=[round(p[j]+t*r[j],4) for j in (0,1)]
                    key=(a["id"],b["id"],*position)
                    if key in seen_crossings:continue
                    seen_crossings.add(key)
                    assert not(a["kind"]==b["kind"]=="soldered_lead_bridge")
                    over=a if b["kind"]=="soldered_lead_bridge" else b
                    under=b if over is a else a
                    crossings.append(dict(id=f"C{len(crossings)+1:02d}",over=over["id"],under=under["id"],position_component_side_mm=position,
                                          instruction="Insulated overpass, no junction. Check physical height and retain insulation."))
    board=pcbnew.LoadBoard(str(DATA/"BCR2OMR-placement.kicad_pcb"));stable(board,"wiring-board")
    graphics=0
    net_groups={}
    for wire in connections:
        if wire["net"] not in net_groups:
            parent=pcbnew.PCB_GROUP(board);parent.SetName("NET "+wire["net"]);stable(parent,"group/net/"+wire["net"]);board.Add(parent);net_groups[wire["net"]]=parent
        group=pcbnew.PCB_GROUP(board);group.SetName(wire["id"]+" | "+wire["net"]);stable(group,"group/"+wire["id"]);board.Add(group);net_groups[wire["net"]].AddItem(group)
        layer=pcbnew.User_2 if wire["kind"]=="soldered_lead_bridge" else pcbnew.User_1
        for i,(a,b) in enumerate(zip(wire["path_mm"],wire["path_mm"][1:])):
            shape=pcbnew.PCB_SHAPE(board);shape.SetShape(pcbnew.SHAPE_T_SEGMENT);shape.SetLayer(layer)
            shape.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(100+a[0]),pcbnew.FromMM(100+a[1])))
            shape.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(100+b[0]),pcbnew.FromMM(100+b[1])))
            shape.SetWidth(pcbnew.FromMM(.45 if layer==pcbnew.User_2 else .25));stable(shape,wire["id"]+f"/segment/{i}");board.Add(shape);group.AddItem(shape);graphics+=1
        p=wire["path_mm"][len(wire["path_mm"])//2]
        label=pcbnew.PCB_TEXT(board);label.SetText(wire["id"]);label.SetLayer(pcbnew.User_3)
        label.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100+p[0]+.6),pcbnew.FromMM(100+p[1]-.6)))
        label.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(.7),pcbnew.FromMM(.7)));stable(label,wire["id"]+"/label");board.Add(label);group.AddItem(label)
    board.GetTitleBlock().SetTitle("BCR2OMR assembly jumper plan - solder-side guides, conditional draft")
    board.GetTitleBlock().SetComment(1,"User.1 insulated jumpers; User.2 lead bridges; User.3 wire IDs. No PCB traces.")
    save_board_stable(DATA/"BCR2OMR-wiring.kicad_pcb",board)
    summary=dict(active_nets=20,connections=len(connections),kinds=dict(Counter(w["kind"] for w in connections)),
                 path_length_mm=round(sum(w["path_length_mm"] for w in connections),3),drawing_segments=graphics,
                 insulated_overpasses=len(crossings),parallel_different_net_overlaps=0,
                 native_copper_tracks=0,manufactured_copper_verified=False,ready_for_soldering=False)
    result=dict(status="conditional assembly wiring draft",placement_sha256=hashlib.sha256((DATA/"placement.json").read_bytes()).hexdigest(),
                coordinate_frame="component-side coordinates; bottom SVG mirrors them for solder-side use",
                layers={"User.1":"insulated solder-side jumpers","User.2":"short soldered lead bridges","User.3":"wire IDs"},
                summary=summary,connections=connections,crossings=crossings,physical_conditions=placement["physical_conditions"],notes=spec["notes"])
    (DATA/"wiring.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    with (DATA/"wire-list.csv").open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=["id","net","kind","side","from_pin","from_hole","to_pin","to_hole","path_length_mm","suggested_cut_length_mm"]);writer.writeheader()
        for w in connections:writer.writerow(dict(id=w["id"],net=w["net"],kind=w["kind"],side=w["side"],from_pin=w["from"]["id"],from_hole=w["from"]["hole"],to_pin=w["to"]["id"],to_hole=w["to"]["hole"],path_length_mm=w["path_length_mm"],suggested_cut_length_mm=w["suggested_cut_length_mm"]))
    with (DATA/"overpass-list.csv").open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=["id","over","under","x_component_mm","y_component_mm","instruction"]);writer.writeheader()
        for c in crossings:writer.writerow(dict(id=c["id"],over=c["over"],under=c["under"],x_component_mm=c["position_component_side_mm"][0],y_component_mm=c["position_component_side_mm"][1],instruction=c["instruction"]))
    print(json.dumps(summary,indent=2))


if __name__=="__main__":main()

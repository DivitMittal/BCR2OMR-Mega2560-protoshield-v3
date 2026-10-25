"""Search for fewer single-side jumper crossovers without changing placement.

All existing terminations, electrical domains and short lead bridges are
preserved. Seeded route-order retries prioritize crossing count, then length
and bends. By default wires are hard obstacles. An explicit crossing penalty
enables insulated overpasses if no planar candidate is found. Positive-length
overlaps and close parallel runs are rejected by continuous geometry checks.
"""
import argparse
from collections import defaultdict
import hashlib
import heapq
import json
import math
from pathlib import Path
import random
import time

from assembly_geometry import point_segment_distance,segment_distance,outside_disks,segment_intersection
from build_assembly_wiring import inside,compress

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts",type=int,default=120)
    parser.add_argument("--solutions",type=int,default=4)
    parser.add_argument("--seed",type=int,default=17)
    parser.add_argument("--spacing-mm",type=float,default=.8)
    parser.add_argument("--crossing-penalty-mm",type=float,default=None,
                        help="Allow expensive insulated overpasses if a planar route cannot be found")
    args=parser.parse_args()
    placement=json.loads((DATA/"placement.json").read_text())
    baseline_path=DATA/"crossover-baseline.json"
    if baseline_path.exists():baseline=json.loads(baseline_path.read_text())
    else:
        baseline=json.loads((DATA/"wiring.json").read_text())
        baseline_path.write_text(json.dumps(baseline,indent=2)+"\n",encoding="utf-8")
    assert baseline["placement_sha256"]==hashlib.sha256((DATA/"placement.json").read_bytes()).hexdigest()
    substrate=json.loads((ROOT/"hardware/protoshield-v3/ks0005.json").read_text())
    holes=json.loads((ROOT/"hardware/protoshield-v3/holes.json").read_text())
    spec=json.loads((DATA/"wiring-spec.json").read_text())
    step=spec["grid_step_mm"];spacing=args.spacing_mm;fanout=1.6
    def node(p):return (round(p[0]/step),round(p[1]/step))
    def point(n):return (round(n[0]*step,4),round(n[1]*step,4))
    def token(p):return (round(p[0],4),round(p[1],4))
    wires={w["id"]:w for w in baseline["connections"]}
    endpoints={name:{token(w[key]["position_mm"]) for key in ("from","to")} for name,w in wires.items()}
    common={(a,b):endpoints[a]&endpoints[b] for a in wires for b in wires if a!=b}
    joints={token(p) for c in placement["components"] for p in c["pads"].values()}
    joints.update(token((h["x_mm"],h["y_mm"])) for h in holes if h["role"] in ("mega_header","socket_header","breakout","icsp"))
    blocked_joint=defaultdict(set)
    for joint in sorted(joints):
        x,y=node(joint);extent=math.ceil(spec["joint_avoidance_radius_mm"]/step)+1
        for i in range(x-extent,x+extent+1):
            for j in range(y-extent,y+extent+1):
                if math.dist(point((i,j)),joint)<spec["joint_avoidance_radius_mm"]:blocked_joint[(i,j)].add(joint)
    polygon=substrate["outline"]["polygon_mm"]
    bounds=(math.floor(min(p[0] for p in polygon)/step),math.floor(min(p[1] for p in polygon)/step),math.ceil(max(p[0] for p in polygon)/step),math.ceil(max(p[1] for p in polygon)/step))
    legal={}
    for name,wire in wires.items():
        allowed=set()
        for i in range(bounds[0],bounds[2]+1):
            for j in range(bounds[1],bounds[3]+1):
                n=(i,j);p=point(n)
                if blocked_joint[n]-endpoints[name] or not inside(p,polygon):continue
                blocked=False
                for zone in substrate["obstructions"]:
                    x1,y1,x2,y2=zone["rectangle_mm"]
                    if not(x1<=p[0]<=x2 and y1<=p[1]<=y2):continue
                    escape=zone["id"] in ("UPPER_HEADERS","LOWER_HEADERS","RIGHT_HEADERS") and any(
                        e["reference"]=="HOST" and x1<=e["position_mm"][0]<=x2 and y1<=e["position_mm"][1]<=y2 and abs(p[0]-e["position_mm"][0])<=spec["header_escape_half_width_mm"] for e in (wire["from"],wire["to"]))
                    if not escape:blocked=True;break
                if not blocked:allowed.add(n)
        legal[name]=allowed
    print(f"Prepared {len(wires)} wires, spacing {spacing} mm, baseline {baseline['summary']['insulated_overpasses']} crossings",flush=True)
    bridges=[name for name,w in wires.items() if w["kind"]=="soldered_lead_bridge"]
    jumpers=[name for name in wires if name not in bridges]
    halo_cache={}
    def halo(path):
        key=tuple(tuple(p) for p in path)
        if key in halo_cache:return halo_cache[key]
        cells=set()
        for a,b in zip(path,path[1:]):
            x1=math.floor((min(a[0],b[0])-spacing)/step);x2=math.ceil((max(a[0],b[0])+spacing)/step)
            y1=math.floor((min(a[1],b[1])-spacing)/step);y2=math.ceil((max(a[1],b[1])+spacing)/step)
            for x in range(x1,x2+1):
                for y in range(y1,y2+1):
                    if point_segment_distance(point((x,y)),a,b)<spacing:cells.add((x,y))
        halo_cache[key]=cells
        return cells

    def route(name,occupied):
        wire=wires[name];a,b=wire["from"]["position_mm"],wire["to"]["position_mm"]
        start,goal=node(a),node(b);base=legal[name];cache={};congestion={}
        def allowed(n):
            if n in cache:return cache[n]
            if n not in base:cache[n]=False;return False
            p=point(n)
            conflicts=sum(not any(math.dist(p,c)<fanout for c in common[(name,previous)]) for previous in occupied.get(n,()))
            congestion[n]=conflicts
            if conflicts and args.crossing_penalty_mm is None:cache[n]=False;return False
            cache[n]=True;return True
        if not allowed(start) or not allowed(goal):return None
        initial=(*start,4);best={initial:0};parents={};queue=[(0,0,initial)];last=None
        while queue:
            _,cost,state=heapq.heappop(queue)
            if cost>best[state]+1e-9:continue
            x,y,direction=state
            if (x,y)==goal:last=state;break
            for d,(dx,dy) in enumerate(((1,0),(0,1),(-1,0),(0,-1))):
                n=(x+dx,y+dy)
                if not allowed(n):continue
                new=(*n,d);value=cost+step+(0 if direction in (4,d) else spec["turn_penalty_mm"])
                value+=congestion.get(n,0)*(args.crossing_penalty_mm or 0)
                if value+1e-9<best.get(new,float("inf")):
                    best[new]=value;parents[new]=state
                    h=(abs(n[0]-goal[0])+abs(n[1]-goal[1]))*step
                    heapq.heappush(queue,(value+h,value,new))
        if last is None:return None
        cells=[]
        while last!=initial:cells.append(last[:2]);last=parents[last]
        cells.append(start);cells.reverse()
        return compress([tuple(a)]+[point(n) for n in cells]+[tuple(b)])

    def assess(paths):
        """Reject overlaps/close parallel runs; allow only explicit overpass disks."""
        names=list(paths);crossings=[];minimum=float("inf")
        for i,a in enumerate(names):
            for b in names[i+1:]:
                centres=common[(a,b)];points=set()
                for p,q in zip(paths[a],paths[a][1:]):
                    for u,v in zip(paths[b],paths[b][1:]):
                        cross=segment_intersection(p,q,u,v)
                        if cross is None:continue
                        if any(math.dist(cross,c)<fanout for c in centres):continue
                        # Positive-length collinear overlaps are never overpasses.
                        r=(q[0]-p[0],q[1]-p[1]);s=(v[0]-u[0],v[1]-u[1])
                        if abs(r[0]*s[1]-r[1]*s[0])<1e-8:
                            k=0 if abs(r[0])>abs(r[1]) else 1
                            if min(max(p[k],q[k]),max(u[k],v[k]))-max(min(p[k],q[k]),min(u[k],v[k]))>1e-6:return None
                        points.add(tuple(round(c,4) for c in cross))
                if points and wires[a]["net"]==wires[b]["net"]:return None
                crossings.extend((a,b,p) for p in sorted(points))
                disks=list(centres)+list(points)
                aa=[part for p,q in zip(paths[a],paths[a][1:]) for part in outside_disks(p,q,disks,fanout)]
                bb=[part for p,q in zip(paths[b],paths[b][1:]) for part in outside_disks(p,q,disks,fanout)]
                for p,q in aa:
                    for u,v in bb:
                        distance=segment_distance(p,q,u,v);minimum=min(minimum,distance)
                        if distance<spacing-1e-5:return None
        return crossings,minimum

    rng=random.Random(args.seed);best_result=None;solutions=0;max_routed=0;failed=None;started=time.monotonic();history=[];best_order=None
    header=lambda name:any(wires[name][e]["reference"]=="HOST" for e in ("from","to"))
    length=lambda name:math.dist(wires[name]["from"]["position_mm"],wires[name]["to"]["position_mm"])
    orders=[sorted(jumpers,key=lambda n:(not header(n),-length(n),n)),sorted(jumpers,key=lambda n:(not header(n),length(n),n)),sorted(jumpers,key=lambda n:(length(n),n)),sorted(jumpers,key=lambda n:(-length(n),n))]
    for attempt in range(args.attempts):
        if attempt<len(orders):order=list(orders[attempt])
        else:
            order=list(best_order or jumpers)
            if attempt%4==0:rng.shuffle(order)
            else:
                for _ in range(1+attempt%3):
                    a,b=rng.sample(range(len(order)),2);order[a],order[b]=order[b],order[a]
            if failed and attempt%3==0:order.remove(failed);order.insert(0,failed)
        paths={};occupied=defaultdict(set);failed=None
        for name in bridges+order:
            path=[tuple(wires[name][e]["position_mm"]) for e in ("from","to")] if name in bridges else route(name,occupied)
            if path is None:failed=name;break
            paths[name]=path
            for n in halo(path):occupied[n].add(name)
        if len(paths)>max_routed:
            max_routed=len(paths);best_order=list(order);print(f"Attempt {attempt+1}: routed {max_routed}/26; elapsed {time.monotonic()-started:.1f}s",flush=True)
        if len(paths)==len(wires):
            assessment=assess(paths)
            if assessment is None:continue
            crossings,minimum=assessment
            solutions+=1
            total=sum(math.dist(p,q) for path in paths.values() for p,q in zip(path,path[1:]));bends=sum(max(0,len(path)-2) for path in paths.values())
            history.append(dict(attempt=attempt+1,crossings=len(crossings),length_mm=round(total,3),bends=bends))
            if best_result is None or (len(crossings),total,bends)<best_result[:3]:
                best_result=(len(crossings),total,bends,paths,minimum,attempt+1);best_order=list(order)
                print(f"BEST {len(crossings)} crossings: attempt {attempt+1}, length {total:.1f} mm, bends {bends}",flush=True)
            if not crossings and solutions>=args.solutions:break
    if best_result is None:
        report=dict(status="search incomplete; previous routing retained",attempts=args.attempts,maximum_routed=max_routed,spacing_mm=spacing,elapsed_seconds=round(time.monotonic()-started,2))
        (DATA/"crossover-planar-search.json" if args.crossing_penalty_mm is None else DATA/"crossover-search.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        raise RuntimeError("No complete candidate passed continuous geometry checks; existing wiring retained")
    crossing_count,total,bends,paths,minimum,best_attempt=best_result
    if crossing_count>=baseline['summary']['insulated_overpasses']:
        raise RuntimeError("No crossing reduction found; previous wiring retained")
    spec["path_overrides"]={name:[list(p) for p in paths[name]] for name in sorted(paths)}
    spec["wire_centerline_separation_mm"]=spacing
    spec["common_joint_fanout_radius_mm"]=fanout
    spec["overpass_clearance_exemption_radius_mm"]=fanout
    spec["optimization_objective"]="minimize crossovers first; reject parallel overlaps and close runs; then total wire length and bends; no placement/netlist changes"
    (DATA/"wiring-spec.json").write_text(json.dumps(spec,indent=2)+"\n",encoding="utf-8")
    report=dict(status="reduced-crossover routing found" if crossing_count else "zero-crossover routing found",placement_changed=False,terminations_changed=False,
                baseline=dict(crossings=baseline["summary"]["insulated_overpasses"],length_mm=baseline["summary"]["path_length_mm"]),
                optimized=dict(crossings=crossing_count,length_mm=round(total,3),bends=bends,minimum_wire_centerline_separation_outside_joints_and_overpasses_mm=round(minimum,6)),
                configured_separation_mm=spacing,common_joint_fanout_radius_mm=fanout,attempts_run=attempt+1,complete_solutions=solutions,
                selected_attempt=best_attempt,seed=args.seed,crossing_penalty_mm=args.crossing_penalty_mm,search_history=history,
                global_minimum_proven=crossing_count==0,
                limits="2D reference geometry only. Wire outside diameter, factory copper and stack height still require physical validation.")
    (DATA/"crossover-optimization.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="search_history"},indent=2),flush=True)


if __name__=="__main__":main()

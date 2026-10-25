"""Independently verify crossings AND continuous wire spacing from final paths.

Different-net intersections, same-net intersections away from a shared
terminal, and collinear overlaps all count. Shared terminal fanout is exempt
only inside its explicitly configured disk. This does not trust the builder's
crossing list or its sampled routing grid.
"""
import json
import math
from pathlib import Path
from assembly_geometry import segment_distance,segment_intersection,outside_disks

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"hardware/assembly-plan"


def check(wires,spacing,fanout,overpass_radius=0):
    minimum=float("inf");violations=[];intersections=[];overlaps=[];same_net_crossings=[];crossing_points=[]
    for i,a in enumerate(wires):
        for b in wires[i+1:]:
            common={tuple(a[e]["position_mm"]) for e in ("from","to")}&{tuple(b[e]["position_mm"]) for e in ("from","to")}
            # Coincident contacts are allowed only when they are the same net.
            assert not common or a["net"]==b["net"]
            points=set()
            for p,q in zip(a["path_mm"],a["path_mm"][1:]):
                for u,v in zip(b["path_mm"],b["path_mm"][1:]):
                    hit=segment_intersection(p,q,u,v)
                    if hit is None or any(math.dist(hit,c)<fanout for c in common):continue
                    r=(q[0]-p[0],q[1]-p[1]);s=(v[0]-u[0],v[1]-u[1])
                    if abs(r[0]*s[1]-r[1]*s[0])<1e-8:
                        k=0 if abs(r[0])>abs(r[1]) else 1
                        if min(max(p[k],q[k]),max(u[k],v[k]))-max(min(p[k],q[k]),min(u[k],v[k]))>1e-6:
                            overlaps.append([a['id'],b['id']])
                    points.add(tuple(round(c,4) for c in hit))
            if points:
                intersections.append([a['id'],b['id']])
                if a['net']==b['net']:same_net_crossings.append([a['id'],b['id']])
                crossing_points.extend(dict(wires=[a['id'],b['id']],position_mm=list(p)) for p in sorted(points))
            def clipped(wire):
                parts=[part for p,q in zip(wire['path_mm'],wire['path_mm'][1:]) for part in outside_disks(p,q,common,fanout)]
                return [part for p,q in parts for part in outside_disks(p,q,points,overpass_radius)] if overpass_radius else parts
            aa=clipped(a);bb=clipped(b)
            pair_min=float("inf")
            for p,q in aa:
                for u,v in bb:
                    distance=segment_distance(p,q,u,v);pair_min=min(pair_min,distance);minimum=min(minimum,distance)
            if pair_min<spacing-1e-5:violations.append(dict(wires=[a["id"],b["id"]],distance_mm=pair_min))
    return dict(wire_pairs_with_intersections=len(intersections),intersecting_pairs=intersections,
                crossing_count=len(crossing_points),crossing_points=crossing_points,
                parallel_overlaps=overlaps,same_net_crossings_away_from_terminals=same_net_crossings,
                spacing_violations=violations,minimum_centerline_distance_mm=round(minimum,6))


def geometry_regressions():
    # Detect crossings at segment interiors and bends, collinear overlap,
    # non-crossing but unacceptably close parallel wires, and intentional forks.
    assert segment_intersection((0,0),(4,0),(2,-2),(2,2))==(2.0,0.0)
    assert segment_intersection((0,0),(2,0),(2,0),(2,2))==(2.0,0.0)
    assert segment_distance((0,0),(4,0),(1,0),(3,0))==0
    assert abs(segment_distance((0,0),(4,0),(0,.5),(4,.5))-.5)<1e-9
    assert len(outside_disks((0,0),(4,0),[(0,0)],1.6))==1
    a=outside_disks((0,0),(4,0),[(0,0)],1.6)[0]
    b=outside_disks((0,0),(0,4),[(0,0)],1.6)[0]
    assert segment_distance(*a,*b)>.8
    def wire(name,net,path):
        return dict(id=name,net=net,path_mm=path,**{'from':{'position_mm':path[0]},'to':{'position_mm':path[-1]}})
    horizontal=wire('A','N1',[(0,0),(6,0)])
    bent=wire('B','N2',[(3,-3),(3,0),(3,3)])
    result=check([horizontal,bent],.8,1.6,1.6)
    assert result['crossing_count']==1 and not result['spacing_violations']
    assert check([horizontal,wire('B','N1',[(3,-3),(3,3)])],.8,1.6,1.6)['same_net_crossings_away_from_terminals']
    assert check([horizontal,wire('B','N2',[(1,0),(5,0)])],.8,1.6,1.6)['parallel_overlaps']
    assert check([horizontal,wire('B','N2',[(0,.5),(6,.5)])],.8,1.6)['spacing_violations']
    fork=check([horizontal,wire('B','N1',[(0,0),(0,6)])],.8,1.6)
    assert fork['crossing_count']==0 and not fork['spacing_violations']


def main():
    geometry_regressions()
    wiring=json.loads((DATA/"wiring.json").read_text());baseline=json.loads((DATA/"crossover-baseline.json").read_text())
    spec=json.loads((DATA/"wiring-spec.json").read_text())
    baseline_result=check(baseline["connections"],0,spec["common_joint_fanout_radius_mm"])
    result=check(wiring["connections"],spec["wire_centerline_separation_mm"],spec["common_joint_fanout_radius_mm"],spec['overpass_clearance_exemption_radius_mm'])
    assert result['crossing_count']<baseline_result['crossing_count'],result
    assert not result['parallel_overlaps'],result
    assert not result['same_net_crossings_away_from_terminals'],result
    assert not result["spacing_violations"],result
    expected={(tuple(sorted(c['wires'])),tuple(c['position_mm'])) for c in result['crossing_points']}
    recorded={(tuple(sorted((c['over'],c['under']))),tuple(c['position_component_side_mm'])) for c in wiring['crossings']}
    assert expected==recorded,(expected,recorded)
    original={w["id"]:(w["net"],w["from"]["id"],w["to"]["id"],w["kind"]) for w in baseline["connections"]}
    assert {w["id"]:(w["net"],w["from"]["id"],w["to"]["id"],w["kind"]) for w in wiring["connections"]}==original
    assert baseline["placement_sha256"]==wiring["placement_sha256"]
    report=dict(status="pass: crossovers reduced; continuous spacing checked outside declared joints/overpasses",
                baseline_recorded_crossings=baseline["summary"]["insulated_overpasses"],baseline_independent=baseline_result,
                optimized=result,configured_centerline_spacing_mm=spec["wire_centerline_separation_mm"],
                common_terminal_fanout_exemption_radius_mm=spec["common_joint_fanout_radius_mm"],
                overpass_clearance_exemption_radius_mm=spec['overpass_clearance_exemption_radius_mm'],
                global_minimum_proven=result['crossing_count']==0,
                placement_unchanged=True,all_26_terminations_and_connection_kinds_preserved=True,
                actual_wire_diameter_verified=False,manufactured_copper_verified=False)
    (DATA/"crossover-validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":main()

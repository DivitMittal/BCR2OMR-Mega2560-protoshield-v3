"""Build an independent, hole-snapped BCR2OMR assembly-placement draft.

Run with KiCad's bundled Python. The original schematic/PCB are read only.
The output intentionally overlays component pads and substrate holes: one
physical hole, two visualization objects. It is not a fabrication PCB.
"""
import argparse
import csv
import hashlib
import json
import math
import os
import re
from pathlib import Path
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "hardware/BCR2OMR Mega2560 Circuit"
OUT = ROOT / "hardware/assembly-plan"
DATA = ROOT / "hardware/protoshield-v3"
NAME = "BCR2OMR Mega2560 Circuit"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stable(item, name):
    item.SetUuid(pcbnew.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,"bcr2omr/assembly/"+name))))


def stamp_footprint(fp, name):
    stable(fp,name)
    for field in fp.GetFields(): stable(field,name+"/field/"+field.GetName())
    for pad in fp.Pads(): stable(pad,name+"/pad/"+pad.GetNumber())
    for i,g in enumerate(fp.GraphicalItems()): stable(g,f"{name}/graphic/{i}")
    for i,z in enumerate(fp.Zones()): stable(z,f"{name}/zone/{i}")


def save_board_stable(path,board):
    pcbnew.SaveBoard(str(path),board)
    # KiCad 10's legacy SWIG exposes PCB_POINT as an opaque pointer. Normalize
    # only those generated anchor IDs in the serialized output, including any
    # matching references, so duplicating a footprint causes no UUID churn.
    text=path.read_text(encoding="utf-8")
    point_ids=re.findall(r'\(point\b.*?\(uuid "([0-9a-f-]+)"\)',text,re.S)
    for i,old in enumerate(point_ids):
        new=str(uuid.uuid5(uuid.NAMESPACE_URL,f"bcr2omr/assembly/serialized-point/{i}"))
        text=text.replace(old,new)
    path.write_text(text,encoding="utf-8")


def rotate(point, angle):
    a=math.radians(angle);x,y=point
    return (round(x*math.cos(a)+y*math.sin(a),4),round(-x*math.sin(a)+y*math.cos(a),4))


def overlap(a,b,gap=0):
    return a[0]<b[2]+gap and b[0]<a[2]+gap and a[1]<b[3]+gap and b[1]<a[3]+gap


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    default=Path(sys.executable).parent.parent/"share/kicad/footprints"
    parser.add_argument("--footprints",type=Path,default=Path(os.environ.get("KICAD10_FOOTPRINT_DIR",default)))
    args=parser.parse_args()
    spec=json.loads((OUT/"placement-spec.json").read_text())
    substrate=json.loads((DATA/"ks0005.json").read_text())
    holes=json.loads((DATA/"holes.json").read_text())
    by_id={h["id"]:h for h in holes}
    grid={(h["x_mm"],h["y_mm"]):h["id"] for h in holes if h["role"]=="proto"}
    validation=ROOT/".validation";validation.mkdir(exist_ok=True)
    cli=Path(sys.executable).with_name("kicad-cli.exe" if os.name=="nt" else "kicad-cli")
    netlist=validation/"assembly-netlist.xml"
    subprocess.run([str(cli),"sch","export","netlist","--format","kicadxml","-o",str(netlist),str(SOURCE/(NAME+".kicad_sch"))],check=True)
    xml=ET.parse(netlist)
    components={c.get("ref"):dict(value=c.findtext("value"),footprint=c.findtext("footprint")) for c in xml.findall("./components/comp")}
    nets=[];pin_net={}
    for n in xml.findall("./nets/net"):
        nodes=sorted((p.get("ref"),p.get("pin")) for p in n.findall("node"))
        nets.append(dict(name=n.get("name"),nodes=[dict(reference=r,pin=p) for r,p in nodes]))
        for r,p in nodes: pin_net[(r,p)]=n.get("name")
    original=pcbnew.LoadBoard(str(SOURCE/(NAME+".kicad_pcb")))
    original_fps={f.GetReference():f for f in original.GetFootprints()}
    assert not set(spec["fixed"]).intersection(spec["free_order"]),"A fixed component cannot also be in free_order"
    references=list(spec["fixed"])+spec["free_order"]
    assert set(references)==set(components)-{f"J{i}" for i in range(1,8)},"The placement specification must include every add-on component exactly once"
    # Compare schematic and PCB connectivity partitions, allowing net-name
    # spelling changes but no changes in the actual reference/pin grouping.
    pcb_groups={}
    for f in original.GetFootprints():
        for p in f.Pads():
            if p.GetNetname(): pcb_groups.setdefault(p.GetNetname(),set()).add((f.GetReference(),p.GetNumber()))
    xml_partitions={frozenset((p["reference"],p["pin"]) for p in n["nodes"]) for n in nets}
    assert {frozenset(v) for v in pcb_groups.values()}==xml_partitions,"Source schematic and PCB connectivity differ"
    fps={};templates={}
    wide=pcbnew.FootprintLoad(str(args.footprints/"Package_TO_SOT_THT.pretty"),"TO-92_Inline_Wide")
    if wide is None: raise RuntimeError("TO-92_Inline_Wide footprint not found")
    # Vendor the unchanged planning footprint so the draft is editable on
    # another machine without relying on our installed library directory.
    library=OUT/"Assembly.pretty";library.mkdir(exist_ok=True)
    stamp_footprint(wide,"formed-Q2-library")
    pcbnew.GetPluginForPath(str(args.footprints/"Package_TO_SOT_THT.pretty")).FootprintSave(str(library),wide)
    # The library writer regenerates field IDs even when the footprint was
    # stamped. Canonicalize that generated library file as well as the PCB.
    library_file=library/"TO-92_Inline_Wide.kicad_mod"
    text=library_file.read_text(encoding="utf-8")
    ids=list(dict.fromkeys(re.findall(r'\(uuid "([0-9a-f-]+)"\)',text)))
    mapping={old:str(uuid.uuid5(uuid.NAMESPACE_URL,f"bcr2omr/assembly/formed-library/{i}")) for i,old in enumerate(ids)}
    text=re.sub(r'"([0-9a-f-]{36})"',lambda m:'"'+mapping.get(m[1],m[1])+'"',text)
    library_file.write_text(text,encoding="utf-8")
    for ref in references:
        source=original_fps[ref]
        assert source.GetValue()==components[ref]["value"]
        f=pcbnew.Cast_to_FOOTPRINT((wide if ref=="Q2" else source).Duplicate(False))
        f.SetReference(ref);f.SetValue(source.GetValue());f.SetOrientationDegrees(0);f.SetPosition(pcbnew.VECTOR2I(0,0))
        for p in f.Pads(): p.SetNetCode(0)
        if ref=="Q2": f.SetFPID(pcbnew.LIB_ID("BCR2OMR_Assembly","TO-92_Inline_Wide"))
        boxes=[g.GetBoundingBox() for g in f.GraphicalItems() if g.GetLayer()==pcbnew.F_CrtYd]
        if not boxes: raise RuntimeError("Missing placement courtyard "+ref)
        bbox=(min(pcbnew.ToMM(b.GetX()) for b in boxes),min(pcbnew.ToMM(b.GetY()) for b in boxes),max(pcbnew.ToMM(b.GetRight()) for b in boxes),max(pcbnew.ToMM(b.GetBottom()) for b in boxes))
        templates[ref]=dict(pads={p.GetNumber():(pcbnew.ToMM(p.GetPosition().x),pcbnew.ToMM(p.GetPosition().y)) for p in f.Pads()},bbox=bbox)
        fps[ref]=f
    active=[n for n in nets if len(n["nodes"])>1 and any(p["reference"] in references for p in n["nodes"])]
    assert len(active)==20
    header_points={net:(by_id[name]["x_mm"],by_id[name]["y_mm"]) for net,name in spec["header_terminations"].items()}
    placed={};gap=spec["courtyard_gap_mm"]
    obstacles=[o["rectangle_mm"] for o in substrate["obstructions"]]
    domain_by_ref={ref:name for name,d in spec["domains"].items() for ref in d["references"]}
    domain_by_net={}
    for net in active:
        domains={domain_by_ref[p["reference"]] for p in net["nodes"] if p["reference"] in domain_by_ref}
        if net["name"] in header_points:domains.add("arduino")
        assert len(domains)==1,"Net crosses electrical domains: "+net["name"]
        domain_by_net[net["name"]]=next(iter(domains))
        net["domain"]=domain_by_net[net["name"]]

    def candidate(ref,anchor,angle):
        h=by_id[anchor];x,y=h["x_mm"],h["y_mm"]
        pin_points={p:(round(x+rotate(v,angle)[0],4),round(y+rotate(v,angle)[1],4)) for p,v in templates[ref]["pads"].items()}
        if any(v not in grid for v in pin_points.values()): return None
        if set(spec.get("excluded_holes",[])).intersection(grid[v] for v in pin_points.values()):return None
        x1,y1,x2,y2=templates[ref]["bbox"]
        corners=[rotate(v,angle) for v in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]]
        box=(x+min(v[0] for v in corners),y+min(v[1] for v in corners),x+max(v[0] for v in corners),y+max(v[1] for v in corners))
        if any(overlap(box,o) for o in obstacles):return None
        if ref in domain_by_ref:
            lo,hi=spec["domains"][domain_by_ref[ref]]["body_x_range_mm"]
            if box[0]<lo or box[2]>hi:return None
        return dict(reference=ref,pin1_hole=anchor,rotation_deg=angle,pads=pin_points,bbox_mm=box,
                    holes={p:grid[v] for p,v in pin_points.items()},anchor_mm=[x,y],domain=domain_by_ref.get(ref,"isolation_boundary" if ref.startswith("U") else "external_connector"))

    def valid(item,others):
        occupied={h for other in others.values() for h in other["holes"].values()}
        return not occupied.intersection(item["holes"].values()) and not any(overlap(item["bbox_mm"],o["bbox_mm"],gap) for o in others.values())

    def cost(items):
        total=0
        for n in active:
            points=[items[p["reference"]]["pads"][p["pin"]] for p in n["nodes"] if p["reference"] in items]
            if n["name"] in header_points: points.append(header_points[n["name"]])
            if not points:continue
            connected=[points.pop()]
            while points:
                d,i=min((math.dist(a,b),i) for a in connected for i,b in enumerate(points))
                total+=d;connected.append(points.pop(i))
        return total

    for ref,entry in spec["fixed"].items():
        item=candidate(ref,entry["pin1_hole"],entry["rotation_deg"])
        if item is None or not valid(item,placed):raise RuntimeError("Invalid fixed placement "+ref)
        placed[ref]=item
    options={}
    for ref in spec["free_order"]:
        options[ref]=[item for anchor in grid.values() for angle in (0,90,180,270) if (item:=candidate(ref,anchor,angle)) is not None]
        choices=[(cost(dict(placed,**{ref:item})),item["pin1_hole"],item["rotation_deg"],item) for item in options[ref] if valid(item,placed)]
        if not choices:raise RuntimeError("No legal placement for "+ref)
        placed[ref]=min(choices,key=lambda x:x[:3])[3]
    for sweep in range(3):
        for ref in spec["free_order"]:
            others={r:v for r,v in placed.items() if r!=ref}
            choices=[(cost(dict(others,**{ref:item})),item["pin1_hole"],item["rotation_deg"],item) for item in options[ref] if valid(item,others)]
            placed[ref]=min(choices,key=lambda x:x[:3])[3]

    board=pcbnew.LoadBoard(str(DATA/"KS0005-reference.kicad_pcb"))
    stable(board,"placement-board")
    substrate_fp=next(iter(board.GetFootprints()))
    substrate_pads={p.GetNumber():p for p in substrate_fp.Pads()}
    net_objects={}
    for n in active:
        net=pcbnew.NETINFO_ITEM(board,n["name"]);board.Add(net);net_objects[n["name"]]=net
    installed=[];endpoints=[]
    for ref in sorted(placed):
        item=placed[ref];fp=fps[ref]
        board.Add(fp);fp.SetOrientationDegrees(item["rotation_deg"])
        x,y=item["anchor_mm"];fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100+x),pcbnew.FromMM(100+y)))
        fp.SetLocked(False)
        for pad in fp.Pads():
            pin=pad.GetNumber();name=pin_net[(ref,pin)]
            if name in net_objects:
                pad.SetNet(net_objects[name]);substrate_pads[item["holes"][pin]].SetNet(net_objects[name])
                endpoints.append(dict(id=ref+":"+pin,reference=ref,pin=pin,net=name,hole=item["holes"][pin],position_mm=list(item["pads"][pin]),domain=domain_by_net[name]))
            else:pad.SetNetCode(0)
        fp.Reference().SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100+(item["bbox_mm"][0]+item["bbox_mm"][2])/2),pcbnew.FromMM(100+item["bbox_mm"][1]-0.6)))
        fp.Reference().SetTextAngle(pcbnew.EDA_ANGLE(0,pcbnew.DEGREES_T));fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(.85),pcbnew.FromMM(.85)))
        stamp_footprint(fp,ref)
        installed.append(dict(item,value=components[ref]["value"],schematic_footprint=components[ref]["footprint"],assembly_footprint=str(fp.GetFPID().GetLibItemName())))
    for name,hole in spec["header_terminations"].items():
        h=by_id[hole];substrate_pads[hole].SetNet(net_objects[name])
        endpoints.append(dict(id="HOST:"+hole,reference="HOST",pin=hole,net=name,hole=hole,position_mm=[h["x_mm"],h["y_mm"]],domain="arduino"))
    board.GetTitleBlock().SetTitle("BCR2OMR ProtoShield assembly placement - conditional draft")
    board.GetTitleBlock().SetComment(0,"Not for fabrication; shared-hole overlays and factory copper require assembly-specific validation")
    save_board_stable(OUT/"BCR2OMR-placement.kicad_pcb",board)
    result=dict(status=spec["status"],source_sha256={suffix:sha(SOURCE/(NAME+suffix)) for suffix in (".kicad_sch",".kicad_pcb")},
                source_components=components,source_nets=nets,assembly_nets=active,components=installed,endpoints=endpoints,
                validation=dict(component_count=len(placed),installed_leads=sum(len(v["pads"]) for v in placed.values()),active_nets=len(active),
                                unique_component_holes=True,courtyard_collisions=0,fixed_keepout_collisions=0,source_connectivity_matches=True,
                                native_tracks=0,wire_length_lower_bound_mm=cost(placed),manufactured_copper_verified=False),
                physical_conditions=spec["physical_conditions"])
    (OUT/"placement.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    rows=[]
    for comp in installed:
        for pin,hole in comp["holes"].items():
            rows.append(dict(reference=comp["reference"],value=comp["value"],pin=pin,hole=hole,net=pin_net[(comp["reference"],pin)],domain=comp["domain"]))
    with (OUT/"component-holes.csv").open("w",newline="",encoding="utf-8") as stream:
        writer=csv.DictWriter(stream,fieldnames=["reference","value","pin","hole","net","domain"]);writer.writeheader();writer.writerows(rows)
    print(json.dumps(result["validation"],indent=2))


if __name__=="__main__":main()

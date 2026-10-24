"""Validate generated geometry against KiCad and the original Mega headers.

Run with KiCad's bundled Python. Reads both boards without changing them.
"""
import json
from pathlib import Path
import pcbnew

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "hardware/protoshield-v3"
spec = json.loads((DATA/"ks0005.json").read_text())
holes = json.loads((DATA/"holes.json").read_text())
topology = json.loads((DATA/"connectivity.json").read_text())
board = pcbnew.LoadBoard(str(DATA/"KS0005-reference.kicad_pcb"))
original = pcbnew.LoadBoard(str(ROOT/"hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pcb"))
footprints = list(board.GetFootprints())
assert len(footprints) == 1 and footprints[0].IsLocked()
fp = footprints[0]
pads = {p.GetNumber():p for p in fp.Pads()}
assert len(pads) == len(holes) == 518
assert len(list(fp.Zones())) == 7
assert not list(board.GetTracks())
for hole in holes:
    pad = pads[hole["id"]]
    assert abs(pcbnew.ToMM(pad.GetPosition().x)-(100+hole["x_mm"]))<0.00001
    assert abs(pcbnew.ToMM(pad.GetPosition().y)-(100+hole["y_mm"]))<0.00001
    assert pad.GetNetCode() == 0, "Factory topology must not be mistaken for circuit nets"
    if hole["role"] == "proto":
        r,c = int(hole["id"][3:5]),int(hole["id"][7:9])
        assert abs(hole["x_mm"]-(c-1)*2.54)<0.00001
        assert abs(hole["y_mm"]-(r-1)*2.54)<0.00001
for group in topology["groups"]:
    assert all(member in pads for member in group["members"])
    assert group["state"] == "documented_connected"
for group in topology.get("inferred_groups",[]):
    assert all(member in pads for member in group["members"])
    assert group["state"] == "inferred_connected"
assert topology["default_relation"] == "unknown"
assert topology["confirmed_isolated_pads"] == []

templates = {f.GetReference():{p.GetNumber():p for p in f.Pads()} for f in original.GetFootprints()}
mapping = [
    ("J2",3,["AREF","GND_TOP"]+[f"D{n:02d}" for n in range(13,7,-1)]),
    ("J4",1,[f"D{n:02d}" for n in range(7,-1,-1)]),
    ("J6",1,[f"D{n:02d}" for n in range(14,22)]),
    ("J1",3,["RESET","3V3","5V","GND_1","GND_2","VIN"]),
    ("J3",1,[f"A{n:02d}" for n in range(8)]),
    ("J5",1,[f"A{n:02d}" for n in range(8,16)]),
]
ax,ay = spec["registration"]["mega_reference_in_model_mm"]
delta = (100+ax-193.98,100+ay-49.2)
comparisons = []
for reference,first,names in mapping:
    comparisons += [("M_"+name,reference,str(first+i)) for i,name in enumerate(names)]
comparisons += [(f"M_RIGHT_R{r+1:02d}_C{c+1}","J7",str(35-2*r+c)) for r in range(18) for c in range(2)]
maximum = 0
for name,reference,number in comparisons:
    current,old = pads[name].GetPosition(),templates[reference][number].GetPosition()
    error = max(abs(pcbnew.ToMM(current.x-old.x)-delta[0]),abs(pcbnew.ToMM(current.y-old.y)-delta[1]))
    maximum = max(maximum,error)
assert maximum<0.00001
assert len(comparisons) == 82
report = dict(kicad=pcbnew.GetBuildVersion(),substrate_pads=518,through_holes=490,
              proto_holes=316,smd_lands=28,locked_footprints=1,keepout_regions=7,
              header_contacts_compared=82,maximum_header_alignment_error_mm=maximum,
              nominal_dimensions_mm=spec["outline"]["nominal_size_mm"],tracks_and_vias=0,
              limitation="Internal consistency and template agreement; not proof of physical fidelity or copper continuity")
(DATA/"geometry-validation.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print(json.dumps(report,indent=2))

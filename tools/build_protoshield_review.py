"""Build a separate locked KS0005 reference board using KiCad's bundled Python.

Does not load or modify the BCR2OMR circuit board.
"""
from pathlib import Path
import uuid
import pcbnew

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "hardware/BCR2OMR Mega2560 Circuit/ProtoShield_V3.pretty"
OUT = ROOT / "hardware/protoshield-v3/KS0005-reference.kicad_pcb"

board = pcbnew.BOARD()
footprint = pcbnew.FootprintLoad(str(LIBRARY), "Mega_ProtoShield_V3")
if footprint is None:
    raise RuntimeError("KiCad could not parse the substrate footprint")
board.Add(footprint)
footprint.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100), pcbnew.FromMM(100)))
footprint.SetReference("SUBSTRATE")
footprint.SetLocked(True)
# Stable IDs make regenerated boards reviewable instead of rewriting every UUID.
def stable(item, name):
    item.SetUuid(pcbnew.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL, "bcr2omr/ks0005/"+name))))

stable(board,"board")
stable(footprint,"substrate")
for field in footprint.GetFields():
    stable(field,"field/"+field.GetName())
for pad in footprint.Pads():
    stable(pad,"pad/"+pad.GetNumber())
for i,item in enumerate(footprint.GraphicalItems()):
    stable(item,f"graphic/{i}")
for i,item in enumerate(footprint.Zones()):
    stable(item,f"keepout/{i}")
board.GetTitleBlock().SetTitle("KS0005 ProtoShield V3 reference reconstruction")
board.GetTitleBlock().SetComment(0, "Physical verification required; not a fabrication design")
pcbnew.SaveBoard(str(OUT), board)
print(f"Saved {OUT}: {footprint.GetPadCount()} pads, locked={footprint.IsLocked()}")

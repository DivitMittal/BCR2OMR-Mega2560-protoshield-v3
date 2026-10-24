"""Query coordinates/connectivity: python tools/query_protoshield.py PAD [PAD]."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pad")
    parser.add_argument("other", nargs="?")
    args = parser.parse_args()
    data = Path(__file__).resolve().parents[1] / "hardware/protoshield-v3"
    holes = {h["id"]:h for h in json.loads((data/"holes.json").read_text())}
    topology = json.loads((data/"connectivity.json").read_text())
    for name in (args.pad,args.other):
        if name is not None and name not in holes:
            parser.error(f"No physical pad named {name}")
    if args.other is None:
        print(json.dumps(holes[args.pad],indent=2))
        return
    state,evidence = ("same_pad" if args.pad == args.other else "unknown"),[]
    for group in topology["groups"]:
        if args.pad in group["members"] and args.other in group["members"]:
            state = group["state"]
            evidence.append(group)
    for group in topology.get("inferred_groups",[]):
        if args.pad in group["members"] and args.other in group["members"]:
            evidence.append(group)  # Remains unknown until the candidate join is verified.
    print(json.dumps(dict(pads=[args.pad,args.other],relation=state,evidence=evidence),indent=2))


if __name__ == "__main__":
    main()

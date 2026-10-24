"""Read-only project audit through Konnect MCP; optionally open the KiCad UI.

Usage: python tools/audit_konnect.py --konnect PATH [--open-ui] --output PATH
The output records actual MCP requests and responses, including failures.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--konnect", required=True)
    parser.add_argument("--open-ui", action="store_true")
    parser.add_argument("--kicad-bin", type=Path, help="KiCad binary directory, for this process only")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--board", type=Path, help="inspect this PCB instead of the circuit PCB")
    parser.add_argument("--references", default="J1,J2,J7", help="comma-separated footprint references")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    project = root / "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pro"
    board = str(args.board.resolve() if args.board else project.with_suffix(".kicad_pcb"))
    environment = os.environ.copy()
    if args.kicad_bin:
        environment["PATH"] = str(args.kicad_bin) + os.pathsep + environment.get("PATH", "")
    process = subprocess.Popen(
        [args.konnect, "--client", "codex"], stdin=subprocess.PIPE,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        encoding="utf-8", cwd=root, env=environment,
    )
    records = []

    def request(method, params):
        msg = {"jsonrpc": "2.0", "id": len(records) + 1, "method": method, "params": params}
        process.stdin.write(json.dumps(msg) + "\n")
        process.stdin.flush()
        while True:
            line = process.stdout.readline()
            if not line:
                raise RuntimeError("Konnect closed stdout before replying")
            response = json.loads(line)
            if response.get("id") == msg["id"]:
                records.append({"request": msg, "response": response})
                return response

    def call(name, arguments=None):
        return request("tools/call", {"name": name, "arguments": arguments or {}})

    try:
        request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "BCR2OMR-audit", "version": "1"}})
        process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        process.stdin.flush()
        call("get_installation_info")
        call("list_toolboxes")
        call("load_toolset", {"name": ["verification", "pcb_board", "pcb_components"]})
        request("tools/list", {})
        call("get_project_info", {"path": str(project)})
        call("get_board_info", {"board": board})
        for reference in args.references.split(","):
            call("get_component_pads", {"board": board, "reference": reference})
        if args.open_ui:
            call("launch_kicad_ui", {"project": str(project), "wait_ready": False})
            call("check_kicad_ui", {"timeout_seconds": 3})
    finally:
        process.terminate()
        process.wait(timeout=10)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    for record in records:
        result = record["response"].get("result", {})
        print(record["request"]["params"].get("name", record["request"]["method"]),
              "ERROR" if result.get("isError") or "error" in record["response"] else "OK")


if __name__ == "__main__":
    main()

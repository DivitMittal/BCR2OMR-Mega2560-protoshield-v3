<h1 align="center">BCR2OMR-Mega2560</h1>

<p align="center">
  <strong>Arduino Mega 2560 circuit design and KS0005 ProtoShield V3 assembly reference.</strong>
</p>

<p align="center">
  <a href="https://www.kicad.org/"><img src="https://img.shields.io/badge/KiCad-10-314CB0?style=for-the-badge&amp;logo=kicad&amp;logoColor=white" alt="KiCad 10" /></a>
  <a href="https://nixos.org/"><img src="https://img.shields.io/badge/Development-Nix-5277C3?style=for-the-badge&amp;logo=nixos&amp;logoColor=white" alt="Nix development environment" /></a>
  <a href="https://github.com/microsoft/apm"><img src="https://img.shields.io/badge/Agent_context-APM-800080?style=for-the-badge" alt="Agent context managed with Microsoft APM" /></a>
</p>

<p align="center">
  <img src="docs/assets/protoshield-v3-top.png" alt="KiCad component-side render of the KS0005 ProtoShield reference model" width="780" />
</p>

---

## Contents

- [Overview](#overview)
- [Quick start](#quick-start)
- [Design status](#design-status)
- [Project structure](#project-structure)
- [Validation](#validation)
- [Coding agents and MCP](#coding-agents-and-mcp)
- [Repository settings](#repository-settings)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)

## Overview

This repository contains the BCR2OMR electrical schematic and preliminary PCB
layout for an **Arduino Mega 2560**, alongside a separate reference model of the
**Keyestudio KS0005 MEGA ProtoShield V3** for planning a physical assembly.

The reference model provides named holes, Mega header coordinates, reserved
hardware regions, and evidence-tagged connectivity. Python tools generate the
model, query individual pads, and check its geometry against the circuit's Mega
template. The repository currently contains hardware design sources and tooling;
Arduino firmware is not included.

## Quick start

Install **KiCad 10** and open either project from KiCad's project manager:

| Project | Open | Purpose |
| --- | --- | --- |
| BCR2OMR circuit | `hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pro` | Electrical schematic and preliminary circuit PCB |
| KS0005 reference | `hardware/protoshield-v3/KS0005-reference.kicad_pro` | Standalone substrate geometry and review |
| Assembly placement | `hardware/assembly-plan/BCR2OMR-placement.kicad_pro` | Conditional component placement draft |
| Assembly wiring | `hardware/assembly-plan/BCR2OMR-wiring.kicad_pro` | Conditional jumper plan with two insulated overpasses |

Footprints and library tables are included under `hardware/`. Keep their relative
directory layout intact when copying or opening a project.

For Linux/macOS, or a suitably configured WSL environment, the optional Nix flake
provides KiCad, APM, and inspection/formatting tools:

```sh
nix develop
# Alternatively, with direnv and nix-direnv installed:
direnv allow
```

The flake currently has no committed `flake.lock`; entering the shell resolves
inputs. Native Windows users can install KiCad and APM directly. Ordinary Python
3 runs the pad query and data generators; tools importing `pcbnew` require
KiCad's Python environment.

## Design status

**The substrate, component placement and jumper routing are available for
review; physical confirmation is still pending.** This is a photographic reconstruction for
assembly planning. Board registration, concealed holes, drills, and copper
continuity still need checking on the actual shield.

| Reference-model feature | Current inventory |
| --- | --- |
| Nominal board envelope | 106 × 56 mm |
| General prototype holes | 316 on a 2.54 mm grid, with intentional gaps |
| Total modeled pads | 518: 490 through-hole positions and 28 SMD lands |
| Mega contacts checked against the circuit template | 82 |
| Fixed-hardware/access reservations | 7 |

Connectivity distinguishes **documented**, **inferred**, and **unknown** relations.
Unassigned nets do not prove physical isolation. See the
[current model and physical-check list](docs/protoshield-v3-model.md) before
using the reference for component placement or wiring.

The separate [assembly placement](docs/assembly-placement.md) and
[jumper plan](docs/assembly-wiring.md) preserve the circuit design. The
[optimized plan](docs/crossover-minimization.md) connects 20 nets with 24
insulated jumpers and two lead bridges, reducing crossovers from 23 to two.
These remain conditional drafts, with factory copper and physical clearances
unverified. See the [PR integration checks](docs/pr-integration-validation.md).

<p align="center">
  <a href="docs/assets/protoshield-v3-layout.svg"><img src="docs/assets/protoshield-v3-layout.svg" alt="Annotated KS0005 layout with physical pad IDs and reserved hardware regions" width="900" /></a>
</p>

## Project structure

```text
.
├── hardware/
│   ├── BCR2OMR Mega2560 Circuit/   # Circuit project and local footprints
│   ├── protoshield-v3/            # KS0005 reference PCB, geometry, connectivity
│   └── assembly-plan/            # Conditional placement and jumper drafts
├── tools/                        # Generators, pad queries, validation, MCP audit
├── docs/                         # Evidence, model limits, review assets, setup
├── flake/                        # Nix dev shell, checks, formatters, action definitions
├── infra/                        # Terranix source for GitHub repository settings
├── .apm/instructions/            # Shared coding-agent rules (maintained source)
├── apm.yml                       # Agent targets and MCP dependencies
├── apm.lock.yaml                 # APM dependency/deployment lock
└── flake.nix                     # Optional development environment
```

Local `.worktrees/`, `source-archive/`, and `.validation/` directories are ignored.
Agent runtime files are generated locally from the APM sources.

## Validation

Query a pad or compare two pads without opening KiCad:

```sh
python tools/query_protoshield.py H_R01_C01
python tools/query_protoshield.py H_R01_C01 H_R01_C02
```

Run ERC/DRC from the repository root, with `kicad-cli` on `PATH` and an existing
`.validation/` directory for local reports:

```sh
kicad-cli sch erc --format json -o .validation/schematic-erc.json "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_sch"
kicad-cli pcb drc --format json -o .validation/board-drc.json "hardware/BCR2OMR Mega2560 Circuit/BCR2OMR Mega2560 Circuit.kicad_pcb"
kicad-cli pcb drc --format json -o .validation/substrate-drc.json hardware/protoshield-v3/KS0005-reference.kicad_pcb
```

`nix flake check` also runs circuit ERC/DRC and repository hooks. Its KiCad check
verifies parsing and report generation; existing violations do not fail it.

The [recorded KiCad 10.0.7 validation](docs/protoshield-v3-validation.md) reports
zero standalone substrate DRC violations and 82 matching Mega contacts. That PCB
has no circuit nets or routing, so the result validates model consistency rather
than electrical correctness. The circuit's recorded baseline is separate:
46 DRC violations and 34 unconnected items.

For regeneration and `pcbnew` geometry checks, follow the commands in the
[model documentation](docs/protoshield-v3-model.md#reproduction-and-checks).

## Coding agents and MCP

[Microsoft Agent Package Manager](https://github.com/microsoft/apm) manages shared
rules for **Codex and Claude Code**, plus the
[Konnect KiCad MCP server](https://github.com/mixelpixx/Konnect).
With APM installed, run from the repository root:

```sh
apm install
apm compile
```

Maintain rules in `.apm/instructions/` and server declarations in `apm.yml`.
APM generates the files each client discovers, including `.codex/config.toml`,
`.mcp.json`, and the agent instruction outputs. These are ignored by Git;
`.codex/` still appears locally because Codex requires that runtime location.

See [agent setup and regeneration](docs/agent-configuration.md) and
[Konnect installation](docs/konnect-mcp.md). KiCad and Konnect are installed
separately; `apm install` configures the MCP entry.

## Documentation

| Guide | Contents |
| --- | --- |
| [Reference model](docs/protoshield-v3-model.md) | Geometry, confidence limits, reproduction, physical checks |
| [Connectivity](docs/protoshield-v3-connectivity.md) | Factory connections, unknown relations, pad queries |
| [Evidence](docs/protoshield-v3-evidence.md) | Selected variant and manufacturer references |
| [Coordinate map](docs/protoshield-v3-coordinate-map.md) | Pad naming and registration |
| [Validation](docs/protoshield-v3-validation.md) | Recorded checks and their limits |
| [Assembly placement](docs/assembly-placement.md) | Component holes, lead forming and placement checks |
| [Assembly wiring](docs/assembly-wiring.md) | Wire list, solder-side views and assembly conditions |
| [Crossover minimization](docs/crossover-minimization.md) | Two-overpass variant and continuous spacing checks |
| [PR integration validation](docs/pr-integration-validation.md) | Checks repeated during integration into main |
| [Historical audit](docs/protoshield-v3-audit.md) | Earlier model issues and corrections |
| [Repository policy](docs/kicad-repository-policy.md) | Tracked design sources and ignored KiCad state |
| [Worktrees](docs/worktrees.md) | Local branch/worktree layout |

## Repository settings

GitHub description, topics, private visibility, and feature/merge settings are
declared in [infra/repository.nix](infra/repository.nix). Terranix generates
Terraform JSON, consumed by OpenTofu or Terraform. Follow the
[import, plan, and apply workflow](infra/README.md) to manage the existing
repository. State and generated configuration stay local; the Nix source and
provider lockfile are versioned.

## Contributing

This is a private repository. See [CONTRIBUTING.md](CONTRIBUTING.md) for the
development workflow and [SECURITY.md](SECURITY.md) for private reporting.

## License

Original project material uses the **BCR2OMR Non-AI Copyleft License 1.0**:
file-level copyleft with restrictions on AI training and unauthorized AI reading.
Copyright holders can expressly authorize coding assistants for project tasks;
that does not authorize model training or dataset reuse.

These are source-available terms, adapted from the NON-AI-MPL template, rather
than an OSI-approved open-source license. See [LICENSE](LICENSE) for the full
terms and [LICENSE-NOTICE.md](LICENSE-NOTICE.md) for scope, provenance, and
third-party exclusions.

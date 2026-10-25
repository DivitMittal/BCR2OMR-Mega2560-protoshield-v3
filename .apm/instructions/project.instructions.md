---
description: BCR2OMR-Mega2560 design, evidence, and repository workflow
applyTo: "**"
---

# BCR2OMR-Mega2560

## Project context

- This is a KiCad 10 hardware project. The electrical design is in
  `hardware/BCR2OMR Mega2560 Circuit/`; the separate KS0005 substrate reference
  is in `hardware/protoshield-v3/`. No firmware is included.
- Read `docs/protoshield-v3-model.md` and
  `docs/protoshield-v3-connectivity.md` before changing substrate geometry,
  placement, connectivity, or assembly plans.
- The substrate is a photo-derived reference with unverified physical dimensions
  and copper topology. Keep documented, inferred, and unknown claims distinct.
  An unassigned KiCad net does not mean a physical pad is isolated.
- Placement and jumper routing remain pending physical substrate confirmation.
  Preserve the circuit schematic and PCB unless the task requires changing them.

## Editing and validation

- Use project-local library tables and portable paths. Preserve KiCad UUIDs and
  locked substrate geometry unless a requested change requires updating them.
- Update deterministic generators and source data together with affected outputs.
  Use KiCad's Python with `pcbnew` for the review builder and geometry validator.
- Run relevant checks from the README and model documentation. Record the exact
  board and whether a result comes from KiCad CLI, file-backed MCP, or live IPC.
  Tool discovery alone is not evidence of a working board-editing connection.
- The circuit has historical ERC/DRC findings; a zero-violation standalone
  substrate check with no circuit nets does not establish electrical correctness.

## Repository and agent configuration

- Follow `docs/kicad-repository-policy.md`. Keep session files, locks, backups,
  Python caches, and diagnostic exports out of Git; use `.validation/` for logs.
  Do not remove active editor locks.
- Linked worktrees belong under ignored `.worktrees/`; imported reference
  archives belong under ignored `source-archive/`.
- Maintain agent rules in `.apm/instructions/` and MCP dependencies in `apm.yml`.
  Run `apm install` and `apm compile` to regenerate the ignored runtime files.
  Do not hand-edit generated `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, or
  `.mcp.json`. Keep `apm.lock.yaml` tracked and free of machine-specific paths.
- Use focused changes and Conventional Commits as described in CONTRIBUTING.md.
- Maintain GitHub repository settings in `infra/repository.nix`; regenerate the
  Terraform JSON with Terranix and inspect the plan. Keep state, saved plans,
  provider downloads, and credentials out of Git; retain the provider lockfile.

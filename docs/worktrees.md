# Local worktree layout

The primary working tree stays at the repository root. All linked working
trees live under the ignored `.worktrees/` directory:

| Directory | Branch |
| --- | --- |
| `.worktrees/kicad-metadata-cleanup` | `kicad-metadata-cleanup` |
| `.worktrees/protoshield-v3-evidence` | `protoshield-v3-evidence` |
| `.worktrees/protoshield-v3-footprint` | `protoshield-v3-footprint` |
| `.worktrees/assembly-placement` | `assembly-placement` |
| `.worktrees/assembly-wiring` | `assembly-wiring` |
| `.worktrees/assembly-low-crossovers` | `assembly-low-crossovers` |

Use `git worktree add .worktrees/<name> <branch>` for future linked trees.
Use `git worktree move` when relocating an existing tree so Git updates its
administrative paths. The nested worktrees and their `.git` pointer files must
never be added to the primary tree's index.

`source-archive/` is local reference material, ignored and untracked. Existing
ZIP copies are retained on disk; earlier Git history is not rewritten. The
editable KiCad source under `hardware/` and curated review assets remain tracked.
Generated session files, locks, backups, Python caches, environments and local
diagnostic output are excluded by `.gitignore`.

# KiCad files and repository policy

Git is the project's version-history authority. Keep the schematic, PCB,
project configuration, local libraries, deterministic generators, source data
and review exports under version control.

Ignore local/generated state:

- `.kicad_prl`: editor session, view state and optional Git user settings;
- `.lck`: live ownership locks that can contain username and hostname;
- `.history/`: the legacy separate design-history repository;
- `*-backups/`, autosaves, backup files and footprint-index caches.

The local, now ignored `source-archive/BCR2OMR Mega2560 Circuit.zip` has been sanitized:
embedded `.history` and the session/lock files are removed. Every retained ZIP
entry has the same uncompressed bytes as before. Actual design and footprint
files were not altered by the cleanup.

The archive is no longer tracked. Its local copy is retained, while actual
editable KiCad source remains in `hardware/`. Linked worktrees live exclusively
under the ignored `.worktrees/` directory; see `worktrees.md`.

KiCad may recreate session and lock files when opened; they remain ignored.
Do not delete an active lock or disable locking while an editor owns a board.
The cleanup moved stale local files out of the workspace into a recoverable
temporary quarantine after confirming that no KiCad editor was running.

The main Git repository and prior commits were not rewritten. Removed imported
history remains recoverable from the earlier source-ZIP version in Git; the
current source ZIP and working design directory contain no nested history.

Local diagnostic output belongs in ignored `.validation/`: MCP and DRC logs can
include absolute machine-specific paths. Commit portable summaries and model
data instead of those logs.

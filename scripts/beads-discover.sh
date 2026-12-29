#!/usr/bin/env bash
# beads-discover.sh — print the canonical list of beads repos to back up.
#
# A .beads dir qualifies ONLY if:
#   • its repo is a PRIMARY git checkout (.git is a directory) — excludes git
#     worktrees and submodules, whose .git is a FILE and whose beads data is
#     shared with / duplicated from the primary repo;
#   • the .beads sits at the repo's git toplevel — excludes nested .beads dirs
#     left in subdirectories (openspec/, tools/, data folders);
#   • it holds a list — a Dolt DB (.beads/dolt) OR an issues.jsonl. An empty
#     issues.jsonl counts too, so a list that lost its content is still seen.
#
# Prints one absolute repo path per line. SHARED by the backup and the verify
# oracle so the "discovered" set is identical for both (no coverage drift).
set -uo pipefail
: "${BEADS_BACKUP_ROOTS:?set BEADS_BACKUP_ROOTS to the directory holding the repos to back up}"
SEARCH_ROOTS=("$BEADS_BACKUP_ROOTS")

find "${SEARCH_ROOTS[@]}" -type d -path '*/.beads' -prune 2>/dev/null | sort | while IFS= read -r b; do
  repo="$(dirname "$b")"
  [ -d "$repo/.git" ] || continue                                          # primary repo only
  [ "$(git -C "$repo" rev-parse --show-toplevel 2>/dev/null)" = "$repo" ] || continue  # toplevel only
  if [ -d "$b/dolt" ] || [ -f "$b/issues.jsonl" ]; then
    printf '%s\n' "$repo"
  fi
done

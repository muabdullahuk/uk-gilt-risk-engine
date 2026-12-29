#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
backup)
  mkdir -p "${HOME}/gilt-backups"
  dest=$(mktemp "${HOME}/gilt-backups/research-XXXXXXXX.tar.gz")
  chmod 600 "$dest"
  tar -czf "$dest" -C "$(dirname "${GILT_STATE:-state}")" "$(basename "${GILT_STATE:-state}")"
  tar -tzf "$dest" >/dev/null
  echo "$dest";;
restore)
  dest=$(mktemp -d "${HOME}/gilt-restored-XXXXXXXX")
  tar --no-same-owner -xzf "$2" -C "$dest"
  echo "$dest";;
update)
  git diff --quiet && git diff --cached --quiet || { echo "Commit local code edits first"; exit 1; }
  git fetch "$(realpath "$2")" HEAD
  git merge --ff-only FETCH_HEAD;;
*) echo "Usage: audit/ops.sh backup | restore <own-backup> | update <release.bundle>"; exit 2;;
esac

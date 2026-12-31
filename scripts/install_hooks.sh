#!/usr/bin/env bash
# Point this clone's Git hooks at the versioned .githooks/ directory.
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

HOOKS_DIR="$(git rev-parse --git-path hooks)"
chmod +x .githooks/pre-commit
mkdir -p "$HOOKS_DIR"
ln -sfn "$ROOT/.githooks/pre-commit" "$HOOKS_DIR/pre-commit"

echo "Installed $HOOKS_DIR/pre-commit -> $ROOT/.githooks/pre-commit"

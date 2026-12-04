#!/usr/bin/env sh
# Point git hooks to .git-hooks so commit-msg checks run automatically.
# The setting is local to this clone, so run it once after cloning.
set -eu

cd "$(dirname "$0")/.."

git config core.hooksPath .git-hooks
echo "core.hooksPath = $(git config --get core.hooksPath)"

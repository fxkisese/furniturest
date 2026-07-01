#!/usr/bin/env bash
set -euo pipefail
REMOTE="${1:-}"
BRANCH="${2:-main}"
COMMIT_MESSAGE="${3:-Update project}"

if ! command -v git >/dev/null 2>&1; then
  echo "git not found. Install git first." >&2
  exit 1
fi

if [ ! -f README.md ]; then
  echo "It looks like you're not in the project root. Run this script from the repository root." >&2
fi

if [ ! -d .git ]; then
  git init
fi

git add -A || true

if git diff --cached --quiet; then
  echo "No changes to commit."
else
  git commit -m "$COMMIT_MESSAGE"
fi

if [ -n "$REMOTE" ]; then
  if ! git remote | grep -q '^origin$'; then
    git remote add origin "$REMOTE"
  else
    git remote set-url origin "$REMOTE"
  fi
fi

if [ -n "$BRANCH" ]; then
  git branch -M "$BRANCH"
fi

if [ -n "$REMOTE" ]; then
  git push -u origin "$BRANCH"
else
  echo "No remote provided. To push, run: git remote add origin <URL>; git push -u origin $BRANCH"
fi

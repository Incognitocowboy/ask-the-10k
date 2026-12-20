#!/usr/bin/env bash
# Deploy the app to a Hugging Face Space (Docker).
# Usage: scripts/push_to_space.sh your-hf-username/ask-the-10k
#
# A Space needs settings at the top of its README, which would look odd on
# GitHub. So this builds a one-off copy of the current commit with that header
# and pushes it to the Space, leaving this repo untouched.
set -euo pipefail

SPACE="${1:?usage: $0 username/space-name}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git archive HEAD | tar -x -C "$TMP"
cd "$TMP"
{
  printf -- '---\ntitle: Ask the 10-K\nemoji: 📄\ncolorFrom: blue\ncolorTo: gray\nsdk: docker\napp_port: 8501\npinned: false\n---\n\n'
  cat README.md
} > README.tmp && mv README.tmp README.md

git init -q -b main
git add -A
git commit -qm "deploy $(date +%Y-%m-%d)"
git push --force "https://huggingface.co/spaces/${SPACE}" main

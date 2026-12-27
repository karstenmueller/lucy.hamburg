#!/usr/bin/env bash
# Set up the pre-commit hook that optimizes images (needs python3).

set -e
cd "$(dirname "$0")/.."

venv="$(git rev-parse --git-common-dir)/image-venv"
python3 -m venv "$venv"
"$venv/bin/pip" install --quiet --disable-pip-version-check 'pillow>=11,<13'
git config core.hooksPath hooks
echo "Images are now optimized before every commit."

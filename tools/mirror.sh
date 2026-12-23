#!/usr/bin/env bash
# Copy the built site in docs/ to the repo root (index.html, archive/, img/, editions.json, sw.js, manifest, icons, .nojekyll).
# GitHub Pages can then serve the same app from either "main /docs" or "main / (root)".
# The root .nojekyll stops Jekyll from trying to read the Markdown files (it fails on the {{ }} in skill/SKILL.md).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/docs"
for f in index.html editions.json sw.js manifest.json icon-180.png icon-192.png icon-512.png .nojekyll; do cp "$f" "$ROOT/$f"; done
for d in archive img; do rm -rf "${ROOT:?}/$d"; cp -r "$d" "$ROOT/$d"; done
echo "mirrored docs/ to the repo root"

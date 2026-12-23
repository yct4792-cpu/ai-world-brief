#!/usr/bin/env bash
# One-command update for the AI World Brief app (GitHub Pages).
# Usage: bash tools/update.sh <edition.json> <images_dir> [push|-]
#   edition.json : the new brief, filled as in skill/SKILL.md (its Chinese copy <id>.zh.json beside it)
#   images_dir   : folder holding the email's PNG attachments, under their email filenames
#   push         : default; commits and pushes to GitHub, which republishes the site in about a minute
#   -            : rebuild only, no commit or push
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$ROOT/docs"; TOOLS="$ROOT/tools"
ED="$1"; IMG="$2"; MODE="${3:-push}"
mkdir -p "$ROOT/editions" "$ROOT/data" "$APP"
python3 -I "$TOOLS/ingest.py" "$APP" "$ED" "$IMG"
ID=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['id'])" "$ED")
if [ "$(realpath "$ED")" != "$(realpath "$ROOT/editions/$ID.json" 2>/dev/null || true)" ]; then
  cp "$ED" "$ROOT/editions/$ID.json"
  ZH="$(dirname "$ED")/$ID.zh.json"; [ -f "$ZH" ] && cp "$ZH" "$ROOT/editions/$ID.zh.json"
fi
python3 -I "$TOOLS/build.py" "$APP"
# Mirror the site to the repo root too, so GitHub Pages works whether its source is "main /docs" or "main / (root)".
bash "$TOOLS/mirror.sh"
if [ "$MODE" = "-" ]; then echo "built only, not pushed"; exit 0; fi
cd "$ROOT"
git add -A
if git diff --cached --quiet; then echo "nothing changed"; exit 0; fi
git -c user.name="AI World Brief bot" -c user.email="noreply@anthropic.com" commit -q -m "Add edition $ID"
git push -q origin HEAD:main && echo "Pushed $ID; GitHub Pages republishes in about a minute"

# AI World Brief app

A bilingual (English / 中文) phone web app built from the twice-daily "AI World Brief" emails.
The site is in `docs/` and is published with GitHub Pages. Every edition is kept by date in `data/brief.db`.

To add a brief: `bash tools/update.sh editions/<id>.json <images_folder> push` (see `skill/SKILL.md`).

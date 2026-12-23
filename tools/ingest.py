#!/usr/bin/env python3
"""Add (or replace) one AI World Brief edition in the app's SQLite archive.

Usage: python3 -I ingest.py <app_folder> <edition.json> [<folder_with_the_email_images>]

edition.json must follow the schema in ../skill/SKILL.md. Every image the edition
names ({"img": "file.png"} blocks) must be a PNG in the images folder (or already
saved in <app_folder>/img/<id>/). Images are copied to <app_folder>/img/<id>/.
If <id>.zh.json sits next to edition.json, it is merged in as the Chinese version.
Re-running for the same id replaces that edition (safe to retry)."""
import json, sqlite3, sys, shutil, pathlib, re, datetime

REQUIRED = ["id", "date", "session", "edition", "headline", "short_headline", "subline",
            "tldr", "story", "concept", "developments", "regions", "numbers", "watch",
            "how_to_read", "sources"]
BLOCK_KEYS = {"p", "ul", "ol", "img", "src"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS editions(
  id TEXT PRIMARY KEY,          -- e.g. 2026-12-23-pm
  date TEXT NOT NULL,           -- YYYY-MM-DD (Malaysia/Singapore date of the brief)
  session TEXT NOT NULL,        -- AM, PM or SAMPLE
  headline TEXT,                -- full headline
  short_headline TEXT,          -- one line for lists
  data_json TEXT NOT NULL,      -- the full edition
  n_images INTEGER DEFAULT 0,
  added_at TEXT
);"""

def db_connect(app):
    app = pathlib.Path(app)
    d = app.parent / "data"   # GitHub repo layout: <root>/data/brief.db
    con = sqlite3.connect(str(d / "brief.db" if d.is_dir() else app / "brief.db"))
    con.execute(SCHEMA)
    return con

def blocks_of(d):
    out = []
    for sec in [d.get("story"), d.get("concept")] + list(d.get("extras") or []) + list(d.get("developments") or []):
        if sec:
            out += sec.get("blocks", [])
    return out

def check(d):
    missing = [k for k in REQUIRED if k not in d]
    if missing:
        sys.exit(f"edition.json is missing: {missing}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-(am|pm|sample)", d["id"]):
        sys.exit("id must look like 2026-12-23-pm (or -am / -sample)")
    if d["session"].upper() not in ("AM", "PM", "SAMPLE"):
        sys.exit("session must be AM, PM or SAMPLE")
    if not d["id"].startswith(d["date"]):
        sys.exit("id and date disagree")
    if re.search(r"https?://|www\.|\]\(|<a\s", json.dumps(d, ensure_ascii=False), re.I):
        sys.exit("edition.json holds a web link; write sources as names only")
    for b in blocks_of(d):
        if not isinstance(b, dict) or not (set(b) & BLOCK_KEYS):
            sys.exit(f"unknown block: {str(b)[:80]}")
    for k in ("tldr", "developments", "regions", "numbers", "watch"):
        if not isinstance(d[k], list):
            sys.exit(f"{k} must be a list")

def main():
    app = pathlib.Path(sys.argv[1]); src = pathlib.Path(sys.argv[2])
    imgdir = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    d = json.loads(src.read_text(encoding="utf-8"))
    check(d)
    zp = src.with_name(f"{d['id']}.zh.json")
    if zp.exists():
        z = json.loads(zp.read_text(encoding="utf-8"))
        if re.search(r"https?://|www\.|\]\(|<a\s", json.dumps(z, ensure_ascii=False), re.I):
            sys.exit("the .zh.json holds a web link; write sources as names only")
        for k in ("headline", "short_headline", "tldr", "story", "developments"):
            if k not in z:
                sys.exit(f"{zp.name} is missing {k}")
        if len(z["developments"]) != len(d["developments"]):
            sys.exit("the Chinese file must have the same number of developments as the English one")
        en_imgs = {b["img"] for b in blocks_of(d) if "img" in b}
        zh_imgs = {b["img"] for b in blocks_of(z) if "img" in b}
        if not zh_imgs <= en_imgs:
            sys.exit(f"the Chinese file names images the English one doesn't: {zh_imgs - en_imgs}")
        d["zh"] = z
    else:
        d.pop("zh", None)
    dest = app / "img" / d["id"]; dest.mkdir(parents=True, exist_ok=True)
    names = [b["img"] for b in blocks_of(d) if "img" in b]
    for n in names:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.png", n):
            sys.exit(f"image name not allowed: {n}")
        target = dest / n
        cand = imgdir / n if imgdir else None
        if cand and cand.exists():
            if cand.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
                sys.exit(f"{n} is not a PNG")
            if cand.resolve() != target.resolve():
                shutil.copyfile(cand, target)
        if not target.exists():
            sys.exit(f"image {n} not found in the images folder")
    con = db_connect(app)
    con.execute("INSERT OR REPLACE INTO editions VALUES(?,?,?,?,?,?,?,?)",
                (d["id"], d["date"], d["session"].upper(), d["headline"], d["short_headline"],
                 json.dumps(d, ensure_ascii=False), len(names),
                 datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")))
    con.commit()
    n = con.execute("SELECT COUNT(*) FROM editions").fetchone()[0]
    print(f"stored {d['id']} ({len(names)} images, Chinese: {'yes' if d.get('zh') else 'no'}); archive now has {n} editions")

if __name__ == "__main__":
    main()

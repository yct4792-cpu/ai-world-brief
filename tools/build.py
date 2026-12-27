#!/usr/bin/env python3
"""Build the AI World Brief app (English + Chinese) from its SQLite archive.

Usage: python3 -I build.py <app_folder>

Reads <app_folder>/brief.db and <app_folder>/../leaderboard.json and writes:
  index.html          newest edition
  archive/<id>.html   one page per edition (by date)
  editions.json       list used by the date picker and search
  sw.js, manifest.json, netlify.toml, icons (icons only if missing)

An edition's Chinese text lives in data_json["zh"] (merged by ingest.py from
editions/<id>.zh.json). If it is missing, the Chinese view shows the English text
with a short notice."""
import json, sys, html, re, pathlib, datetime, sqlite3
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import products as PR

TOOLS = pathlib.Path(__file__).resolve().parent
TEMPLATE = (TOOLS / "template.html").read_text(encoding="utf-8")
MYT = datetime.timezone(datetime.timedelta(hours=8))
RANK = {"SAMPLE": 0, "AM": 1, "PM": 2}
BASE = ""  # URL prefix: "" on Netlify, "/ai-world-brief" on GitHub Pages (set from ../site.json)
LANGS = ("en", "zh")
esc = lambda s: html.escape(str(s), quote=True)

FLAG_REGION = {"🇺🇸": "US", "🇨🇳": "CN", "🇪🇺": "EU", "🇩🇪": "EU", "🇫🇷": "EU", "🇬🇧": "EU", "🇳🇱": "EU", "🇮🇪": "EU",
               "🇯🇵": "AP", "🇰🇷": "AP", "🇸🇬": "AP", "🇲🇾": "AP", "🇮🇳": "AP", "🇦🇺": "AP", "🇹🇼": "AP", "🇮🇩": "AP", "🇻🇳": "AP"}
REGION_NAME = {"US": ("US", "美国"), "CN": ("China", "中国"), "EU": ("Europe", "欧洲"), "AP": ("Asia-Pacific", "亚太"), "GL": ("Global / markets", "全球 / 市场")}
TOPICS = [  # (en, zh, keywords searched in the English text)
    ("Chips & export rules", "芯片与出口管制", ["chip bill", "export", "match act", "nvidia", "commerce", "location", "asml", "crescent island"]),
    ("China AI", "中国 AI", ["china", "chinese", "deepseek", "kimi", "moonshot", "qwen", "huawei", "tencent", "bytedance", "alibaba"]),
    ("OpenAI", "OpenAI", ["openai", "gpt-"]),
    ("Anthropic", "Anthropic", ["anthropic", "claude"]),
    ("Google", "谷歌", ["google", "gemini", "deepmind"]),
    ("Safety", "AI 安全", ["safety", "rsi", "goal drift", "interpretability", "sandbox", "guardrail", "chernobyl"]),
    ("Cyber", "网络安全", ["cyber", "hack", "breach", "exploit", "quantum"]),
    ("Money & markets", "资金与市场", ["ipo", "stock", "nasdaq", "valuation", "debt", "bitcoin", "shares", "revenue"]),
]
CO_KEYS = [("facts", ["fact", "事实"]), ("why", ["why", "为何", "为什么", "意义", "重要", "理由"]),
           ("caveat", ["caveat", "verification", "注意", "提醒", "存疑", "核实", "说明"]),
           ("watch", ["watch", "关注", "看点"]), ("update", ["update", "更新", "进展"])]

def fmt(s):
    t = html.escape(str(s), quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t

def plain(s): return re.sub(r"\*+", "", str(s))

def co_kind(text):
    m = re.match(r"\s*\*\*(.+?)\*\*", text)
    if not m: return None
    lab = m.group(1).lower()
    if len(lab) > 40: return None
    for k, words in CO_KEYS:
        if any(w in lab for w in words): return k
    return None

def L(d, lang, key, default=None):
    """Field in the chosen language, falling back to English."""
    if lang == "zh":
        z = d.get("zh") or {}
        if z.get(key) not in (None, "", []): return z[key]
    v = d.get(key, default)
    return default if v is None else v

def blocks(bl, eid, cls):
    out = []
    for b in bl:
        if "p" in b:
            k = co_kind(b["p"])
            out.append(f'<div class="co {k} {cls}"><p>{fmt(b["p"])}</p></div>' if k else f'<p class="{cls}">{fmt(b["p"])}</p>')
        elif "ul" in b:
            out.append(f'<ul class="{cls}">' + "".join(f"<li>{fmt(x)}</li>" for x in b["ul"]) + "</ul>")
        elif "ol" in b:
            out.append(f'<ol class="{cls}">' + "".join(f"<li>{fmt(x)}</li>" for x in b["ol"]) + "</ol>")
        elif "src" in b:
            out.append(f'<div class="src {cls}">{"来源：" if cls == "zh" else "Sources: "}{fmt(b["src"])}</div>')
        elif "img" in b:
            path = f"{BASE}/img/{eid}/{esc(b['img'])}"
            tk = "要点：" if cls == "zh" else "Takeaway:"
            cap = f'<figcaption><b>{tk}</b> {fmt(b["takeaway"])}</figcaption>' if b.get("takeaway") else ""
            out.append(f'<figure class="{cls}"><a href="{path}"><img src="{path}" alt="{esc(plain(b.get("alt", "Chart")))}" loading="lazy"></a>{cap}</figure>')
    return "".join(out)

def bi(fn):
    """Run fn(lang) for both languages and join (each element carries its own en/zh class)."""
    return "".join(fn(l) for l in LANGS)

def span2(en, zh): return f'<span class="en">{en}</span><span class="zh">{zh}</span>'

def regions_of(flags):
    rs = []
    for f, r in FLAG_REGION.items():
        if f in (flags or "") and r not in rs: rs.append(r)
    return rs or ["GL"]

def label(r, lang="en"):
    dt = datetime.date.fromisoformat(r["date"])
    if lang == "zh":
        s = {"SAMPLE": "样刊", "AM": "早间", "PM": "晚间"}[r["session"]]
        return f'{dt.year}年{dt.month}月{dt.day}日 · {s}'
    s = "Sample" if r["session"] == "SAMPLE" else r["session"]
    return f'{dt.strftime("%a %d %b %Y")} · {s}'

def row(r, cur_id, newest_id):
    href = f"{BASE}/" if r["id"] == newest_id else f"{BASE}/archive/{r['id']}.html"
    cls = "row cur" if r["id"] == cur_id else "row"
    return (f'<a class="{cls}" href="{href}"><span class="rt"><span class="rd">{span2(esc(label(r)), esc(label(r, "zh")))}</span><br>'
            f'{span2(esc(r["short_headline"]), esc(r.get("short_zh") or r["short_headline"]))}</span></a>')

def edition_text(d):
    parts = [d["headline"], d["subline"], d.get("note", "")] + d["tldr"]
    for sec in [d["story"], d.get("concept") or {"blocks": []}] + list(d.get("extras") or []) + list(d["developments"]):
        parts.append(sec.get("title", ""))
        for b in sec["blocks"]:
            parts += [b.get("p", ""), b.get("takeaway", "")] + b.get("ul", []) + b.get("ol", [])
    parts += [t for _, t in d["regions"]] + [f"{a} {b}" for a, b in d["numbers"]] + d["watch"]
    return plain(" ".join(parts)).lower()

def heat_table(rows, cur):
    idx = next(i for i, r in enumerate(rows) if r["id"] == cur["id"])
    cols = list(reversed(rows[idx: idx + 6]))  # oldest -> current
    counts = []
    for r in cols:
        t = edition_text(json.loads(r["data_json"]))
        counts.append([sum(len(re.findall(r"\b" + re.escape(k), t)) for k in kws) for _, _, kws in TOPICS])
    mx = max([c for cc in counts for c in cc] + [1])
    head = "".join(f'<th class="{"cur" if r["id"] == cur["id"] else ""}">{datetime.date.fromisoformat(r["date"]).day}<br>'
                   f'{span2({"SAMPLE": "S", "AM": "AM", "PM": "PM"}[r["session"]], {"SAMPLE": "样", "AM": "早", "PM": "晚"}[r["session"]])}</th>' for r in cols)
    body = []
    for ti, (en, zh, _) in enumerate(TOPICS):
        cells = []
        for ci in range(len(cols)):
            v = counts[ci][ti]; a = v / mx
            col = "#fff" if a > .55 else "var(--ink)"
            cells.append(f'<td style="background:rgba(106,76,226,{0.08 + a * 0.85:.2f});color:{col}">{v}</td>')
        body.append(f'<tr><td class="tn">{span2(esc(en), esc(zh))}</td>{"".join(cells)}</tr>')
    return f'<table class="heat"><tr><th></th>{head}</tr>{"".join(body)}</table>'

def nums_html(items, cls, n=None):
    ks = ["k1", "k2", "k3", "k4", "k5", "k6"]
    items = items if n is None else items[:n]
    return "".join(f'<div class="num {ks[i % 6]} {cls}"><div class="v">{fmt(v)}</div><div class="t">{fmt(t)}</div></div>' for i, (v, t) in enumerate(items))

SET_ZH = {"max": "最高", "xhigh": "超高", "high": "高", "medium": "中", "low": "低", "persistent mode": "持续模式", "": "默认"}

def company_sheet(c, lb, sid, flag):
    key = c.get("key") or c["company"]
    rows = [r for r in lb.get("aa_rows", []) if r[3] == key]
    models = {}
    for rk, m, st, co, sc, dt in rows:
        mm = models.setdefault(m, {"best": sc, "rank": rk, "date": dt, "sets": []})
        mm["sets"].append((st, sc, rk))
        if sc > mm["best"]: mm.update(best=sc, rank=rk)
    allmax = max([r[4] for r in lb.get("aa_rows", [])] + [1])
    trs = []
    for i, (m, v) in enumerate(sorted(models.items(), key=lambda kv: -kv[1]["best"]), 1):
        sets = " · ".join(f'{span2(esc(st or "default"), SET_ZH.get(st, st))} {sc:g} (#{rk})' for st, sc, rk in sorted(v["sets"], key=lambda x: -x[1]))
        trs.append(f'<div class="sm"><div class="smh"><span class="smr">#{v["rank"]}</span><span class="smn">{esc(m)}</span><b>{v["best"]:g}</b></div>'
                   f'<div class="tr"><span class="fl" style="display:block;width:{v["best"] / allmax * 100:.1f}%"></span></div>'
                   f'<div class="sms">{span2("Settings: ", "推理强度：")}{sets}</div>'
                   f'<div class="sms">{span2("On the board since ", "上榜日期：")}{esc(v["date"])}</div></div>')
    aa_html = "".join(trs) or f'<div class="small">{span2("No model in the listed top 60.", "没有模型进入所列前 60。")}</div>'
    ar = [r for r in lb.get("arena_rows", []) if r[3] == key]
    ar_html = "".join(f'<div class="ar"><span class="smr">#{rk}</span><span class="smn">{esc(m)}{(" (" + esc(st) + ")") if st else ""}</span><b>{e}</b></div>' for rk, m, st, co, e in ar) \
        or f'<div class="small">{span2("Not in the LMArena top 30.", "未进入 LMArena 前 30。")}</div>'
    n = len(models)
    return (f'<div class="sheet" id="{sid}" role="dialog" aria-modal="true"><a class="shade" href="#m" data-close="1" aria-label="Close"></a><div class="sp {c["country"]}">'
            f'<div class="sph"><div><div class="label">{span2("Company detail", "公司详情")}</div><h2 style="margin:4px 0 0">{flag} {span2(esc(c["company"]), esc(c.get("company_zh") or c["company"]))}</h2></div>'
            f'<a class="x" href="#m" data-close="1" aria-label="Close">✕</a></div>'
            f'<div class="gap" style="grid-template-columns:1fr 1fr"><div class="gl {c["country"]}"><div class="v">{c["aa"]:g}</div><div class="t">{span2("best AA score", "最高 AA 分")}</div></div>'
            f'<div class="gl {c["country"]}"><div class="v">{n}</div><div class="t">{span2("model in the top 60" if n == 1 else "models in the top 60", "进入前 60 的模型")}</div></div></div>'
            f'<h3>📊 {span2("Artificial Analysis Intelligence Index", "Artificial Analysis 智能指数")}</h3>'
            f'<div class="small" style="margin:2px 0 8px">{span2("Each model at its best setting; # is its overall rank among all companies.", "每个模型按其最佳设置显示；# 为在所有公司中的总排名。")}</div>{aa_html}'
            f'<h3 style="margin-top:14px">🗳️ {span2("LMArena (people’s votes)", "LMArena（用户投票）")}</h3>'
            f'<div class="small" style="margin:2px 0 8px">{span2("Elo rating from blind side-by-side votes; # is its overall rank.", "盲测投票得出的 Elo 评分；# 为总排名。")}</div>{ar_html}'
            f'<div class="small" style="margin-top:12px">{span2("Only models in the top 60 of 112 index entries and the Arena top 30 are listed, as of ", "只列出指数 112 项中前 60 项以及 Arena 前 30 名的模型，截至 ")}{esc(lb["as_of"])}.</div>'
            f'</div></div>')

def models_html(lb):
    if not lb:
        return ('<div class="card small">' + span2("Model rankings will appear after the next update.", "模型排名将在下次更新后显示。") + "</div>", "")
    cs = sorted(lb["companies"], key=lambda c: -c["aa"])
    mx = max(c["aa"] for c in cs)
    flag = {"US": "🇺🇸", "CN": "🇨🇳", "EU": "🇪🇺"}
    best = {}
    for c in cs: best.setdefault(c["country"], c)
    gap = "".join(f'<div class="gl {k}"><div class="v">{best[k]["aa"]:g}</div><div class="t">{span2("Best " + REGION_NAME[k][0], REGION_NAME[k][1] + "最高")}<br>{esc(best[k]["company"].split(" (")[0])}</div></div>'
                  for k in ("US", "CN", "EU") if k in best)
    bars = "".join(f'<div class="lbbar {c["country"]}"><span class="rk">{i}</span><span class="nm">{flag.get(c["country"], "")} {esc(c["company"].split(" (")[0])}</span>'
                   f'<span class="tr"><span class="fl" style="display:block;width:{c["aa"] / mx * 100:.1f}%"></span></span><b>{c["aa"]:g}</b></div>' for i, c in enumerate(cs, 1))
    legend = '<div class="legend">' + "".join(f'<span class="{k}"><i></i>{span2(REGION_NAME[k][0], REGION_NAME[k][1])}</span>' for k in ("US", "CN", "EU")) + "</div>"
    cards = []; sheets = []
    for i, c in enumerate(cs, 1):
        price = f'${c["price_in"]:g}' if c.get("price_in") is not None else "—"
        arena = f'{c["arena"]}' if c.get("arena") else "—"
        op = {True: span2("Yes", "是"), False: span2("No", "否"), None: "—"}[c.get("open")]
        arena_note = (f'<div class="ms">{span2("Arena score is for " + esc(c["arena_model"]), "Arena 分数对应 " + esc(c["arena_model"]))}</div>'
                      if c.get("arena") and c.get("arena_model") and c["arena_model"] != c["model"] else "")
        sid = f"co{i}"
        sheets.append(company_sheet(c, lb, sid, flag.get(c["country"], "")))
        cards.append(
            f'<a class="mc {c["country"]}" href="#{sid}" data-sheet="{sid}"><div class="mh"><span class="mn">{flag.get(c["country"], "")} {span2(esc(c["company"]), esc(c.get("company_zh") or c["company"]))}</span><span class="rkb">#{i}</span></div>'
            f'<div class="ms">{esc(c["model"])} · {span2("released " + esc(c["released"]), "发布于 " + esc(c["released"]))}</div>'
            f'<div class="mg"><div><b>{c["aa"]:g}</b><span>{span2("AA index", "AA 指数")}</span></div><div><b>{arena}</b><span>{span2("Arena score", "Arena 评分")}</span></div>'
            f'<div><b>{price}</b><span>{span2("$ / 1M input", "每百万输入 $")}</span></div></div>'
            f'{arena_note}<div class="mt">{span2(fmt(c.get("note", "")), fmt(c.get("note_zh") or c.get("note", "")))}</div>'
            f'<div class="ms" style="margin-top:4px">{span2("Open weights: ", "开源权重：")}{op}</div>'
            f'<div class="more">{span2("Tap to see all its models and ranks", "点按查看全部模型和排名")} ›</div></a>')
    also = "".join(f'<li>{span2(fmt(a["text"]), fmt(a.get("text_zh") or a["text"]))}</li>' for a in lb.get("also", []))
    dt = datetime.date.fromisoformat(lb["as_of"])
    main = (
        f'<div class="card"><h2>🏆 {span2("Top 10 AI companies by their best model", "前十大 AI 公司（按各自最强模型）")}</h2>'
        f'<div class="small" style="margin-bottom:10px">{span2("Rankings as of " + dt.strftime("%d %b %Y"), "排名截至 " + f"{dt.year}年{dt.month}月{dt.day}日")}. '
        f'{span2("AA index = Artificial Analysis Intelligence Index, a blend of many tests (higher is smarter).", "AA 指数即 Artificial Analysis 智能指数，综合多项测试（越高越聪明）。")}</div>'
        f'<div class="gap">{gap}</div><div>{bars}</div>{legend}</div>'
        f'<div class="card"><h2>📋 {span2("Company by company", "逐家对比")}</h2><div class="tip" style="margin-left:0">{span2("Tap a company to see every ranked model.", "点按公司查看其全部上榜模型。")}</div>{"".join(cards)}'
        f'<div class="small">{span2("Arena score = LMArena Elo rating from people voting between two anonymous answers. — means not in its top 30.", "Arena 评分 = LMArena 由用户在两个匿名回答中投票得出的 Elo 分数。— 表示未进入前 30。")}</div></div>'
        f'<div class="card"><h2>📌 {span2("Also worth knowing", "其他值得了解")}</h2><ul class="body" style="padding-left:20px;margin:0">{also}</ul></div>'
        f'<div class="card small">{span2("Sources: ", "来源：")}{esc(lb["aa_source"])} · {esc(lb["arena_source"])} · {esc(lb["price_source"])}. '
        f'{span2("Scores for the newest models are often based on the maker’s own settings and can change as testers re-run them.", "最新模型的分数常基于厂商自己的设置，重新测试后可能变化。")}</div>')
    main += "".join(sheets)
    mini = "".join(f'<div class="lbbar {c["country"]}"><span class="rk">{i}</span><span class="nm">{flag.get(c["country"], "")} {esc(c["model"])}</span>'
                   f'<span class="tr"><span class="fl" style="display:block;width:{c["aa"] / mx * 100:.1f}%"></span></span><b>{c["aa"]:g}</b></div>' for i, c in enumerate(cs[:3], 1))
    mini += f'<div class="small">{span2("Artificial Analysis Intelligence Index, " + dt.strftime("%d %b"), "Artificial Analysis 智能指数，" + f"{dt.month}月{dt.day}日")}</div>'
    return main, mini

def page(d, rows, newest_id, built, lb_main, lb_mini, prd):
    eid = d["id"]
    has_zh = bool(d.get("zh"))
    ks = ["k1", "k2", "k3", "k4", "k5", "k6"]
    # developments
    devs = []
    for i, dv in enumerate(d["developments"]):
        rs = regions_of(dv.get("flags"))
        zdv = ((d.get("zh") or {}).get("developments") or [None] * 99)
        zdv = zdv[i] if i < len(zdv) and zdv[i] else dv
        chips = "".join(f'<span class="chip {r}">{span2(REGION_NAME[r][0], REGION_NAME[r][1])}</span>' for r in rs)
        devs.append(f'<details class="card dev {rs[0]}"{" open" if i == 0 else ""}><summary><span class="dn">{i + 1}</span><span class="st"><h3>'
                    f'{span2(fmt(dv["title"]), fmt(zdv["title"]))} {esc(dv.get("flags", ""))}</h3><div class="chips">{chips}</div></span><span class="chev">›</span></summary>'
                    f'<div class="db body">{blocks(dv["blocks"], eid, "en")}{blocks(zdv["blocks"], eid, "zh")}</div></details>')
    if not devs:
        devs.append('<div class="card small">' + span2("Not in this edition.", "本期没有此部分。") + "</div>")
    # regions
    zreg = L(d, "zh", "regions")
    def reg_html(lang):
        src = d["regions"] if lang == "en" else zreg
        out = []
        for a, b in src:
            rk = regions_of(a)[0]
            out.append(f'<div class="rg {rk} {lang}"><div class="rn">{esc(a)}</div><p>{fmt(b)}</p></div>')
        return "".join(out) or f'<div class="small {lang}">—</div>'
    # region bars
    cnt = {k: 0 for k in REGION_NAME}
    for dv in d["developments"]:
        for r in regions_of(dv.get("flags")): cnt[r] += 1
    mxc = max(cnt.values()) or 1
    regbars = "".join(f'<div class="br {k}"><span>{span2(REGION_NAME[k][0], REGION_NAME[k][1])}</span><span class="tr"><span class="fl" style="display:block;width:{cnt[k] / mxc * 100:.0f}%"></span></span><b>{cnt[k]}</b></div>'
                      for k in ("US", "CN", "EU", "AP", "GL") if cnt[k] or k != "GL")
    n_img = sum(1 for sec in [d["story"], d.get("concept") or {"blocks": []}] + list(d.get("extras") or []) + list(d["developments"]) for b in sec["blocks"] if "img" in b)
    active = sum(1 for a, b in d["regions"] if not re.match(r"\s*(nothing new|no )", plain(b), re.I))
    glance = (f'<div class="gl k1"><div class="v">{len(d["developments"])}</div><div class="t">{span2("in-depth stories", "深度报道")}</div></div>'
              f'<div class="gl k2"><div class="v">{active}/{len(d["regions"])}</div><div class="t">{span2("regions with news", "有新闻的地区")}</div></div>'
              f'<div class="gl k3"><div class="v">{n_img}</div><div class="t">{span2("charts &amp; diagrams", "图表与示意图")}</div></div>')
    extras = ""
    zex = (d.get("zh") or {}).get("extras") or []
    for i, x in enumerate(d.get("extras") or []):
        zx = zex[i] if i < len(zex) else x
        extras += f'<div class="card body"><h2>{span2(fmt(x["title"]), fmt(zx["title"]))}</h2>{blocks(x["blocks"], eid, "en")}{blocks(zx["blocks"], eid, "zh")}</div>'
    banner = "" if eid == newest_id else (f'<a class="oldbar" href="{BASE}/">📜 {span2("Older edition: " + esc(label(d | {"session": d["session"].upper()})) + ". Tap for the latest →", "往期简报：" + esc(label(d | {"session": d["session"].upper()}, "zh")) + "。点此查看最新 →")}</a>')
    note = bi(lambda l: f'<div class="note {l}">{fmt(L(d, l, "note"))}</div>' if L(d, l, "note") else "")
    zhmissing = "" if has_zh else '<div class="note zh"><b>提示：</b>这一期暂时没有中文翻译，下面显示英文原文。</div>'
    nxt_en = f'Next edition: {esc(d["next_edition"])}.<br>' if d.get("next_edition") and eid == newest_id else ""
    nxt_zh = f'下一期：{esc(L(d, "zh", "next_edition"))}。<br>' if d.get("next_edition") and eid == newest_id else ""
    concept = d.get("concept") or {"title": "Not in this edition", "blocks": []}
    zconcept = L(d, "zh", "concept") or concept
    rep = {
        "EDITION": span2(esc(d["edition"]), esc(L(d, "zh", "edition"))),
        "HEADLINE": span2(fmt(d["headline"]), fmt(L(d, "zh", "headline"))),
        "SUBLINE": span2(fmt(d["subline"]), fmt(L(d, "zh", "subline"))),
        "BANNER": banner, "NOTE": note, "ZHMISSING": zhmissing, "GLANCE": glance, "REGBARS": regbars,
        "TLDR": bi(lambda l: "".join(f'<li class="{ks[i % 6]} {l}" data-n="{i + 1}">{fmt(x)}</li>' for i, x in enumerate(L(d, l, "tldr")))),
        "STORY_TITLE": span2(fmt(d["story"]["title"]), fmt(L(d, "zh", "story")["title"])),
        "STORY": blocks(d["story"]["blocks"], eid, "en") + blocks(L(d, "zh", "story")["blocks"], eid, "zh"),
        "CONCEPT_TITLE": span2(fmt(concept["title"]), fmt(zconcept["title"])),
        "CONCEPT": blocks(concept["blocks"], eid, "en") + blocks(zconcept["blocks"], eid, "zh"),
        "EXTRAS": extras, "DEVS": "".join(devs), "REGIONS": bi(reg_html),
        "NUMS_TOP": bi(lambda l: nums_html(L(d, l, "numbers"), l, 4)), "NUMS": bi(lambda l: nums_html(L(d, l, "numbers"), l)),
        "WATCH": bi(lambda l: "".join(f'<li class="{l}">{fmt(x)}</li>' for x in L(d, l, "watch"))),
        "HEAT": heat_table(rows, d),
        "HOWTO": bi(lambda l: f'<p class="{l}">{fmt(L(d, l, "how_to_read"))}</p>'),
        "SOURCES": fmt(d["sources"]),
        "MODELS": lb_main, "LB_MINI": lb_mini,
        "RECENT": "".join(row(r, eid, newest_id) for r in rows[:4]),
        "ARCHIVE": "".join(row(r, eid, newest_id) for r in rows),
        "BASE": BASE, "COUNT": str(len(rows)), "BUILT": built, "NEXT_EN": nxt_en, "NEXT_ZH": nxt_zh, "CUR_ID": eid,
    }
    newest_page = eid == newest_id
    lk = prd["link"] if newest_page else prd["link_out"]
    for k in ("TLDR", "STORY", "CONCEPT", "EXTRAS", "DEVS", "REGIONS", "WATCH"):
        rep[k] = lk(rep[k])
    # The explainers live on the newest page only; older pages link to them.
    rep.update({"NEWTAB": prd["tab"] if newest_page else prd["tab_out"], "NEWTODAY": prd["today"] if newest_page else "",
                "PSHEETS": prd["sheets"] if newest_page else ""})
    out = TEMPLATE
    for k, v in rep.items():
        out = out.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", out)
    if left:
        sys.exit(f"unfilled placeholders: {set(left)}")
    return out

def ensure_static(app):
    (app / "manifest.json").write_text(json.dumps({
        "name": "AI World Brief", "short_name": "AI Brief", "start_url": f"{BASE}/", "scope": f"{BASE}/",
        "display": "standalone", "background_color": "#24165e", "theme_color": "#2b1d6b",
        "icons": [{"src": f"{BASE}/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": f"{BASE}/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}))
    if not BASE:
        (app / "netlify.toml").write_text('[[headers]]\n  for = "/*"\n  [headers.values]\n    Cache-Control = "no-cache"\n')
    else:
        (app / ".nojekyll").write_text("")
    if not (app / "icon-512.png").exists():
        from PIL import Image, ImageDraw, ImageFont
        for s in (180, 192, 512):
            im = Image.new("RGB", (s, s)); dr = ImageDraw.Draw(im)
            for i in range(s):
                c = tuple(int(a + (b - a) * i / s) for a, b in zip((91, 63, 214), (36, 22, 94)))
                dr.line([(0, i), (s, i)], fill=c)
            try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(s * .34))
            except Exception: f = ImageFont.load_default()
            t = "AI"; w = dr.textlength(t, font=f); dr.text(((s - w) / 2, s * .2), t, font=f, fill="white")
            for k, x in enumerate((.3, .5, .7)):
                r = s * .05; y = s * .74
                dr.ellipse([s * x - r, y - r, s * x + r, y + r], fill=("#ff9a5c" if k == 1 else "#c9bcff"))
            im.save(app / f"icon-{s}.png")

def db_path(app):
    """The archive lives in <root>/data/brief.db in the GitHub repo, or <app>/brief.db in the older layout."""
    d = app.parent / "data"
    return d / "brief.db" if d.is_dir() else app / "brief.db"

def main():
    global BASE
    app = pathlib.Path(sys.argv[1])
    sj = app.parent / "site.json"
    if sj.exists():
        BASE = json.loads(sj.read_text()).get("base", "").rstrip("/")
    lbp = app.parent / "leaderboard.json"
    lb = json.loads(lbp.read_text(encoding="utf-8")) if lbp.exists() else None
    lb_main, lb_mini = models_html(lb)
    con = sqlite3.connect(str(db_path(app))); con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute("SELECT id,date,session,headline,short_headline,data_json FROM editions")]
    if not rows:
        sys.exit("archive is empty")
    for r in rows:
        r["short_zh"] = ((json.loads(r["data_json"]).get("zh") or {}).get("short_headline") or "")
    rows.sort(key=lambda r: (r["date"], RANK.get(r["session"], 1)), reverse=True)
    newest = rows[0]["id"]
    built = datetime.datetime.now(MYT).strftime("%d %b %Y, %-I:%M %p")
    pp = app.parent / "products.json"
    prods = json.loads(pp.read_text(encoding="utf-8")) if pp.exists() else []
    eds = []
    for r in rows:
        d = json.loads(r["data_json"])
        eds.append((r["id"], label(d | {"session": d["session"].upper()}) + " · " + r["short_headline"],
                    label(d | {"session": d["session"].upper()}, "zh") + " · " + (r["short_zh"] or r["short_headline"]),
                    json.dumps({k: v for k, v in d.items() if k != "zh"}, ensure_ascii=False)))
    prd = PR.render(prods, eds, BASE, newest, rows[0]["date"])
    (app / "archive").mkdir(exist_ok=True)
    keep = set()
    for r in rows:
        d = json.loads(r["data_json"])
        htmlp = page(d, rows, newest, built, lb_main, lb_mini, prd)
        (app / "archive" / f"{r['id']}.html").write_text(htmlp, encoding="utf-8"); keep.add(f"{r['id']}.html")
        if r["id"] == newest:
            (app / "index.html").write_text(htmlp, encoding="utf-8")
    for f in (app / "archive").glob("*.html"):
        if f.name not in keep: f.unlink()
    lst = []
    for r in rows:
        d = json.loads(r["data_json"]); z = d.get("zh") or {}
        text = " ".join([d["headline"], d["subline"], d["story"]["title"]] + d["tldr"] + [x["title"] for x in d["developments"]])
        tz = " ".join([z.get("headline", ""), z.get("subline", ""), (z.get("story") or {}).get("title", "")] + z.get("tldr", []) + [x.get("title", "") for x in z.get("developments", [])])
        lst.append({"id": r["id"], "date": r["date"], "session": r["session"], "short": r["short_headline"],
                    "short_zh": r["short_zh"], "text": plain(text), "text_zh": plain(tz)})
    (app / "editions.json").write_text(json.dumps(lst, ensure_ascii=False), encoding="utf-8")
    stamp = datetime.datetime.now(MYT).strftime("%Y%m%d%H%M")
    (app / "sw.js").write_text(
        "// Network first, so each new brief shows as soon as you're online; cached copy when offline.\n"
        f"const CACHE='ai-brief-{stamp}';\n"
        f"const B='{BASE}';\n"
        "self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(CACHE).then(c=>c.addAll([B+'/',B+'/index.html',B+'/manifest.json',B+'/editions.json']).catch(()=>{})));});\n"
        "self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});\n"
        "self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(CACHE).then(c=>c.put(e.request,cp));return r;}).catch(()=>caches.match(e.request).then(r=>r||caches.match(B+'/index.html'))));});\n")
    ensure_static(app)
    nz = sum(1 for r in rows if r["short_zh"])
    print(f"built {len(rows)} editions ({nz} with Chinese); newest {newest}; leaderboard: {'yes, ' + lb['as_of'] if lb else 'missing'}; explainers: {len(prods)}")

if __name__ == "__main__":
    main()

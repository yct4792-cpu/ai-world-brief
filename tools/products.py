"""New AI tab: plain-word explainers for new AI products, chips and programmes.

Data: products.json at the repo root (a list of entries, schema in skill/SKILL.md).
build.py calls render(...) once and puts the result on every page:
  tab        the "New AI" tab (timeline, landscape map, comparison tables, lists)
  today      a small "New this week" card for the Today tab
  sheets     one pop-up sheet per product (placed outside the tabs so any tab can open it)
  link(html) wraps product names in edition text so a tap opens that product's sheet
"""
import html, re, datetime

esc = lambda s: html.escape(str(s), quote=True)

def fmt(s):
    t = html.escape(str(s), quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)

def span2(en, zh): return f'<span class="en">{en}</span><span class="zh">{zh}</span>'

CATS = [  # id, en, zh, emoji, one-line description en, zh
    ("agent", "Personal agents", "个人智能体", "🤖", "Assistants that work for you in the background: messages, errands, your computer.", "在后台替你办事的助手：消息、跑腿、操作电脑。"),
    ("dev", "Coding agents", "编程智能体", "💻", "AI that writes, fixes and ships software.", "能写代码、修代码、发布软件的 AI。"),
    ("frontier", "Frontier models", "前沿模型", "🏔️", "The smartest general models each lab sells today.", "各家实验室目前对外提供的最强通用模型。"),
    ("restricted", "Invite-only and paused", "受邀使用或已暂停", "🔒", "Models judged too risky or too new for everyone, lent to vetted partners.", "被认为风险太高或太新、只借给受审核伙伴的模型。"),
    ("fast", "Fast, cheap and open models", "快速、低价和开源模型", "⚡", "Smaller models that cost far less; many can be downloaded free.", "小得多、便宜得多的模型，许多可以免费下载。"),
    ("media", "Voice, video and images", "语音、视频和图像", "🎙️", "Real-time talking, seeing and making pictures or video.", "实时对话、看画面、生成图片或视频。"),
    ("science", "Science and maths", "科学与数学", "🔬", "AI producing new research results.", "AI 产出新的研究成果。"),
    ("chip", "AI chips", "AI 芯片", "🧩", "The hardware the models run on, and the US-China race over it.", "模型运行所需的硬件，以及中美围绕它的竞争。"),
    ("sovereign", "National and regional AI", "国家与地区 AI", "🌏", "Models built by and for one country or region.", "由某个国家或地区打造、服务本地的模型。"),
]
CAT = {c[0]: c for c in CATS}
STATUS = {"public": ("Available", "已上线", "s-pub"), "preview": ("Preview", "预览", "s-pre"),
          "partner-only": ("Invite only", "仅限受邀", "s-inv"), "open-weights": ("Open weights", "开源权重", "s-open"),
          "paused": ("Paused", "已暂停", "s-pau"), "announced": ("Announced", "已宣布", "s-ann")}
FLAG = {"US": "🇺🇸", "CN": "🇨🇳", "EU": "🇪🇺", "JP": "🇯🇵", "SG": "🇸🇬", "IN": "🇮🇳", "KR": "🇰🇷", "OTHER": "🌐"}
SHORT = {"agent": ("Agents", "智能体"), "dev": ("Coding", "编程"), "frontier": ("Frontier", "前沿"), "restricted": ("Invite", "受邀"),
         "fast": ("Fast/open", "快速开源"), "media": ("Media", "媒体"), "science": ("Science", "科学"), "chip": ("Chips", "芯片"), "sovereign": ("National", "国家")}
SUBNAME = {"agent": ("Agents", "智能体"), "dev": ("Coding", "编程"), "frontier": ("Top AI", "顶级模型"), "restricted": ("Invite", "受邀"),
           "fast": ("Cheap/open", "快速开源"), "media": ("Voice", "语音视频"), "science": ("Science", "科学"), "chip": ("Chips", "芯片"), "sovereign": ("National", "国家")}
COLS = [("US", "US", "美国", {"US"}), ("CN", "China", "中国", {"CN"}), ("XX", "Europe & Asia", "欧洲和亚洲", {"EU", "JP", "SG", "IN", "KR", "OTHER"})]
COMPARE = ("agent", "dev", "frontier", "fast")  # categories that get a side-by-side table

# Extra names the briefs use for a product, besides its own name.
ALIASES = {
    "chatgpt-dots": ["ChatGPT dots", "ChatGPT Dots", "Dots"], "meta-muse": ["Muse Network", "Muse agents", "Meta Muse", "Muse"],
    "gemini-agent": ["Gemini agent"], "github-copilot": ["GitHub Copilot", "Copilot"], "google-antigravity": ["Google Antigravity", "Antigravity"],
    "openai-codex": ["Codex"], "gpt-6-3-astra": ["GPT-6.3 Astra"], "claude-opus-5-6": ["Claude Opus 5.6", "Opus 5.6", "Sonnet 5.6"],
    "gemini-4": ["Gemini 4 Neon", "Gemini 4", "Argon"], "claude-fable-5-2": ["Claude Fable 5.2", "Fable 5.2"],
    "gpt-ada": ["GPT-Ada", "Voyager"], "gemini-titanium": ["Gemini Titanium"], "gpt-6-2-cyber": ["GPT-6.2 Cyber", "Daybreak Red"],
    "claude-mythos-5-2": ["Claude Mythos 5.2", "Mythos 5.2"], "openai-bsd-proof": ["Birch–Swinnerton-Dyer", "Birch and Swinnerton-Dyer"],
    "gemini-helium": ["Gemini Helium", "Gemini Hydrogen"], "hy4-1-flash": ["Hy4.1 Flash", "Hy4"],
    "deepseek-v4-1-flash": ["DeepSeek-V4.1-Flash-1214", "DeepSeek V4.1-Flash-1214", "V4.1-Flash-1214", "V4.1 Flash"],
    "mistral-5": ["Mistral 5 Flash", "Mistral 5 Nano", "Mistral 5", "NemoChonk"], "qwen4": ["Qwen4-Max", "Qwen4"],
    "gpt-live-1-2": ["GPT-Live-1.2", "GPT-Live"], "gemini-live": ["Gemini Live"], "inkling-interaction": ["Inkling"],
    "nano-banana-3": ["Nano Banana 3"], "seedance-2-6": ["Seedance 2.6", "Seed World"], "amazon-ergo": ["Amazon Ergo"], "crescent-island": ["Crescent Island"], "noetra": ["Noetra"], "sea-lion": ["SEA-LION"],
    "baidu-xiaoda": ["Baidu Xiaoda", "Xiaoda"],
    "glm-5-4": ["GLM-5.4", "GLM 5.4"],
    "alexa-for-shopping": ["Alexa for Shopping"], "artex": ["Artex", "ARTEX"],
    "workbuddy": ["WorkBuddy"], "doubao-work": ["Doubao Work"], "qianwen-office": ["Qianwen Office", "QwenWork", "Qwen Office"], "qoder": ["Qoder"],
    "mistral-vibe": ["Mistral Vibe", "Vibe"], "grok-4-7": ["Grok 4.7"], "alphafold-kinome": ["AlphaFold Kinome"], "claude-conjectures": ["Claude Conjectures"], "eim1": ["EIM-1"],
    "openai-jalapeno": ["Jalapeño"], "moore-threads-s6000": ["Moore Threads S6000", "MTT S6000", "S6000"],
}

def L(p, key, lang):
    v = p.get(f"{key}_{lang}")
    return v if v not in (None, "", []) else p.get(f"{key}_en")

def latest(p):
    ds = [m[0] for m in p.get("milestones") or []] + [p["launched"]]
    return max(ds)

def d_en(s):
    d = datetime.date.fromisoformat(s); return d.strftime("%-d %b %Y")

def d_zh(s):
    d = datetime.date.fromisoformat(s); return f"{d.year}年{d.month}月{d.day}日"

def badge(p):
    en, zh, cls = STATUS.get(p["status"], STATUS["public"])
    return f'<span class="sb {cls}">{span2(en, zh)}</span>'

def nm(p):
    """Short display name for chips, table headers and lists."""
    return span2(esc(p.get("short") or p["name"]), esc(p.get("short_zh") or p.get("short") or p.get("name_zh") or p["name"]))

def chip(p, small=False):
    return f'<a class="pc c-{p["category"]}{" sm" if small else ""}" href="#p-{p["id"]}" data-sheet="p-{p["id"]}">{nm(p)}</a>'


def alias_map(prods):
    m = {}
    for p in prods:
        for a in [p["name"], p.get("short")] + ALIASES.get(p["id"], []):
            if not a: continue
            m.setdefault(a, p["id"])
    return m

def make_linker(prods, base=None):
    """base=None: link to sheets on this page; otherwise link to the newest page's sheets."""
    amap = alias_map(prods)
    names = sorted(amap, key=len, reverse=True)
    rx = re.compile(r"(?<![A-Za-z0-9_\-])(" + "|".join(re.escape(n) for n in names) + r")(?![A-Za-z0-9_\-])")
    def link(h):
        out, depth = [], 0
        for part in re.split(r"(<[^>]+>)", h):
            if part.startswith("<"):
                tag = part[1:].split()[0].lower().rstrip(">") if len(part) > 2 else ""
                if tag == "a": depth += 1
                elif tag == "/a": depth = max(0, depth - 1)
                out.append(part)
            elif depth or not part.strip():
                out.append(part)
            else:
                out.append(rx.sub((lambda mm: f'<a class="pl" href="#p-{amap[mm.group(1)]}" data-sheet="p-{amap[mm.group(1)]}">{mm.group(1)}</a>') if base is None
                                  else (lambda mm: f'<a class="pl" href="{base}/#p-{amap[mm.group(1)]}">{mm.group(1)}</a>'), part))
        return "".join(out)
    return link, amap

def mentions(prods, editions):
    """editions: list of (id, label_en, label_zh, english_text). Returns {product_id: [edition tuples]}."""
    amap = alias_map(prods)
    names = sorted(amap, key=len, reverse=True)
    rx = re.compile(r"(?<![A-Za-z0-9_\-])(" + "|".join(re.escape(n) for n in names) + r")(?![A-Za-z0-9_\-])")
    out = {p["id"]: [] for p in prods}
    for e in editions:
        hit = {amap[m] for m in rx.findall(e[3])}
        for pid in hit: out[pid].append(e)
    return out

def timeline_svg(prods, end):
    """Dots for every milestone from 1 Sep to the end date, one row per category."""
    start = datetime.date(end.year, 9, 1) if end.month >= 9 else end - datetime.timedelta(days=120)
    span = (end - start).days or 1
    W, LW, RH, TOP = 360, 84, 26, 22
    used = [c for c in CATS if any(p["category"] == c[0] for p in prods)]
    H = TOP + RH * len(used) + 8
    # December (the latest month) gets 60% of the width so its many launches don't overlap
    cut = end.replace(day=1)
    if cut <= start: cut = start + datetime.timedelta(days=span // 2)
    a, b = (cut - start).days or 1, (end - cut).days or 1
    usable = W - LW - 10
    x = lambda d: LW + ((d - start).days / a * usable * .4 if d < cut else usable * .4 + (d - cut).days / b * usable * .6)
    g = [f'<svg viewBox="0 0 {W} {H}" class="tls" role="img" aria-label="Release timeline">']
    m = start.replace(day=1)
    while m <= end:
        if m >= start:
            g.append(f'<line x1="{x(m):.1f}" y1="{TOP - 6}" x2="{x(m):.1f}" y2="{H - 6}" class="gl0"/>'
                     f'<text x="{x(m) + 2:.1f}" y="12" class="tx">{m.strftime("%b")}</text>')
        m = (m.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    for dd in (8, 15, 22):
        if cut.replace(day=dd) <= end:
            g.append(f'<text x="{x(cut.replace(day=dd)):.1f}" y="12" class="tx">{dd}</text>')
    for i, c in enumerate(used):
        y = TOP + RH * i + RH / 2
        g.append(f'<line x1="{LW}" y1="{y}" x2="{W - 6}" y2="{y}" class="gl1"/>'
                 f'<text x="4" y="{y + 4}" class="tx b">{c[3]} {span2(*SHORT[c[0]])}</text>')
        for p in (p for p in prods if p["category"] == c[0]):
            ds = sorted({datetime.date.fromisoformat(mm[0]) for mm in (p.get("milestones") or [])} | {datetime.date.fromisoformat(p["launched"])})
            for d in ds:
                if start <= d <= end:
                    g.append(f'<a href="#p-{p["id"]}" data-sheet="p-{p["id"]}"><circle cx="{x(d):.1f}" cy="{y}" r="4.6" class="dt c-{c[0]}"><title>{esc(p.get("short") or p["name"])} · {d.isoformat()}</title></circle></a>')
    g.append("</svg>")
    # SVG text can't hold spans, so render the labels per language
    s = "".join(g)
    en = re.sub(r'<span class="en">(.*?)</span><span class="zh">.*?</span>', r"\1", s)
    zh = re.sub(r'<span class="en">.*?</span><span class="zh">(.*?)</span>', r"\1", s)
    return f'<div class="en">{en}</div><div class="zh">{zh}</div>'

def week_list(prods, end, days=31):
    ev = []
    for p in prods:
        first = {"paused": ["Paused", "已暂停"], "announced": ["Announced", "宣布"], "partner-only": ["Opened to invited partners", "向受邀伙伴开放"]}.get(p["status"], ["Released", "发布"])
        for mm in (p.get("milestones") or []) + [[p["launched"]] + first]:
            d = datetime.date.fromisoformat(mm[0])
            if 0 <= (end - d).days <= days: ev.append((d, p, mm))
    seen, rows = set(), []
    for d, p, mm in sorted(ev, key=lambda t: t[0], reverse=True):
        if (p["id"], d) in seen: continue
        seen.add((p["id"], d))
        rows.append(f'<a class="ev c-{p["category"]}" href="#p-{p["id"]}" data-sheet="p-{p["id"]}"><span class="evd">{span2(d.strftime("%-d %b"), f"{d.month}月{d.day}日")}</span>'
                    f'<span class="evt"><b>{nm(p)}</b> {FLAG.get(p["country"], "")}<br>'
                    f'<span class="evs">{span2(fmt(mm[1]), fmt(mm[2] if len(mm) > 2 else mm[1]))}</span></span></a>')
    return "".join(rows[:24])

def landscape(prods):
    head = "".join(f'<th>{span2(en, zh)}</th>' for _, en, zh, _ in COLS)
    trs = []
    for c in CATS:
        ps = [p for p in prods if p["category"] == c[0]]
        if not ps: continue
        tds = "".join("<td>" + "".join(chip(p, True) for p in ps if p["country"] in cs) + "</td>" for _, _, _, cs in COLS)
        trs.append(f'<tr><th class="c-{c[0]}">{c[3]}<br>{span2(c[1], c[2])}</th>{tds}</tr>')
    return f'<div class="scroll"><table class="land"><tr><th></th>{head}</tr>{"".join(trs)}</table></div>'

def compare_table(ps):
    def cell(p, k):
        if k == "maker": return f'{FLAG.get(p["country"], "")} {span2(esc(p["company"]), esc(p.get("company_zh") or p["company"]))}'
        if k == "date": return span2(d_en(p["launched"]), d_zh(p["launched"]))
        if k == "status": return badge(p)
        if k == "price": return span2(fmt(p.get("price_en") or "Not published"), fmt(p.get("price_zh") or p.get("price_en") or "未公布"))
        if k == "access": return span2(fmt(p["access_en"]), fmt(L(p, "access", "zh")))
        if k == "aa":
            v = (p.get("scores") or {}).get("aa"); return f"<b>{esc(v)}</b>" if v not in (None, "") else "—"
    rows = [("maker", "Maker", "公司"), ("date", "First launched", "首次发布"), ("status", "Status", "状态"), ("price", "Price", "价格"), ("access", "Who can use it", "谁能用")]
    if any((p.get("scores") or {}).get("aa") for p in ps): rows.insert(3, ("aa", "AA index", "AA 指数"))
    head = "".join(f'<th><a href="#p-{p["id"]}" data-sheet="p-{p["id"]}">{nm(p)}</a></th>' for p in ps)
    body = "".join(f'<tr><th>{span2(en, zh)}</th>' + "".join(f"<td>{cell(p, k)}</td>" for p in ps) + "</tr>" for k, en, zh in rows)
    return f'<div class="scroll"><table class="cmp"><tr><th></th>{head}</tr>{body}</table></div>'

def sheet(p, by_id, ment, base, newest):
    c = CAT[p["category"]]
    sc = p.get("scores") or {}
    facts = [(span2("Who can use it", "谁能用"), span2(fmt(p["access_en"]), fmt(L(p, "access", "zh")))),
             (span2("Price", "价格"), span2(fmt(p.get("price_en") or "Not published"), fmt(p.get("price_zh") or p.get("price_en") or "未公布")))]
    for k, en, zh in (("aa", "AA intelligence index", "AA 智能指数"), ("params", "Size", "规模"), ("context", "Memory (context)", "上下文长度")):
        if sc.get(k) not in (None, ""): facts.append((span2(en, zh), esc(sc[k])))
    fg = "".join(f'<div class="pf"><div class="pfl">{a}</div><div class="pfv">{b}</div></div>' for a, b in facts)
    how = "".join(f'<li class="{l}">{fmt(x)}</li>' for l in ("en", "zh") for x in L(p, "how", l))
    rivals = "".join(chip(by_id[r]) for r in p.get("rivals") or [] if r in by_id)
    ms = "".join(f'<li><span class="msd">{span2(d_en(m[0]), d_zh(m[0]))}</span>{span2(fmt(m[1]), fmt(m[2] if len(m) > 2 else m[1]))}</li>' for m in p.get("milestones") or [])
    cav = "".join(f'<div class="co caveat {l}"><p><b>{"Caveat:" if l == "en" else "注意："}</b> {fmt(L(p, "caveat", l))}</p></div>' for l in ("en", "zh") if L(p, "caveat", l))
    eds = ment.get(p["id"]) or []
    ed_html = "".join(f'<a class="row" href="{base}/{"" if e[0] == newest else "archive/" + e[0] + ".html"}"><span class="rt">{span2(esc(e[1]), esc(e[2]))}</span></a>' for e in eds[:8]) \
        or f'<div class="small">{span2("Not named in a brief yet; added from wider news.", "简报中尚未提及；来自更广泛的新闻。")}</div>'
    return (f'<div class="sheet" id="p-{p["id"]}" role="dialog" aria-modal="true"><a class="shade" href="#m" data-close="1" aria-label="Close"></a><div class="sp c-{c[0]}">'
            f'<div class="sph"><div><div class="label">{c[3]} {span2(c[1], c[2])}</div>'
            f'<h2 style="margin:4px 0 2px">{span2(esc(p["name"]), esc(p.get("name_zh") or p["name"]))}</h2>'
            f'<div class="small">{FLAG.get(p["country"], "")} {span2(esc(p["company"]), esc(p.get("company_zh") or p["company"]))} · {span2(d_en(p["launched"]), d_zh(p["launched"]))} {badge(p)}</div></div>'
            f'<a class="x" href="#m" data-close="1" aria-label="Close">✕</a></div>'
            f'<div class="ptag">{span2(fmt(p["tagline_en"]), fmt(L(p, "tagline", "zh")))}</div>'
            f'<div class="pfg">{fg}</div>'
            f'<h3>💡 {span2("What it is", "这是什么")}</h3><p>{span2(fmt(p["what_en"]), fmt(L(p, "what", "zh")))}</p>'
            f'<h3>⚙️ {span2("How it works", "怎么运作")}</h3><ul class="body">{how}</ul>'
            f'<div class="co why"><p><b>{span2("Why it matters:", "为何重要：")}</b> {span2(fmt(p["why_en"]), fmt(L(p, "why", "zh")))}</p></div>'
            f'<h3>⚖️ {span2("Compared with rivals", "与对手相比")}</h3><p>{span2(fmt(p["vs_en"]), fmt(L(p, "vs", "zh")))}</p>'
            + (f'<div class="pcs">{rivals}</div>' if rivals else "") + cav +
            (f'<h3>🗓️ {span2("Key dates", "关键日期")}</h3><ul class="msl">{ms}</ul>' if ms else "") +
            f'<h3>📰 {span2("In your briefs", "在你的简报中")}</h3>{ed_html}'
            f'<div class="src">{span2("Sources: ", "来源：")}{esc(" · ".join(p.get("sources") or []))}</div>'
            f'</div></div>')

def render(prods, editions, base, newest_id, newest_date):
    """editions: list of (id, label_en, label_zh, english_text), newest first."""
    if not prods:
        empty = f'<div class="card small">{span2("Explainers will appear after the next update.", "解说将在下次更新后显示。")}</div>'
        return {"tab": empty, "today": "", "sheets": "", "link": lambda h: h, "tab_out": empty, "link_out": lambda h: h}
    for p in prods:
        if re.search(r"https?://|www\.", str(p)): raise SystemExit(f"products.json: web link in {p['id']} (names only, no links)")
    link, _ = make_linker(prods)
    ment = mentions(prods, editions)
    by_id = {p["id"]: p for p in prods}
    end = datetime.date.fromisoformat(newest_date)
    month = [p for p in prods if 0 <= (end - datetime.date.fromisoformat(latest(p))).days <= 31]
    n_inv = sum(1 for p in prods if p["status"] in ("partner-only", "paused"))
    n_open = sum(1 for p in prods if p["status"] == "open-weights")
    glance = (f'<div class="glance"><div class="gl k1"><div class="v">{len(prods)}</div><div class="t">{span2("explained", "已解说")}</div></div>'
              f'<div class="gl k3"><div class="v">{len(month)}</div><div class="t">{span2("in the news this month", "本月有新动态")}</div></div>'
              f'<div class="gl k5"><div class="v">{n_inv}</div><div class="t">{span2("invite-only or paused", "受邀或暂停")}</div></div></div>')
    legend = '<div class="legend">' + "".join(f'<span class="c-{c[0]}"><i></i>{span2(c[1], c[2])}</span>' for c in CATS) + "</div>"
    secs = []
    for c in CATS:
        ps = sorted((p for p in prods if p["category"] == c[0]), key=latest, reverse=True)
        if not ps: continue
        lst = "".join(f'<a class="prow c-{c[0]}" href="#p-{p["id"]}" data-sheet="p-{p["id"]}"><span class="pn">{span2(esc(p["name"]), esc(p.get("name_zh") or p["name"]))} {FLAG.get(p["country"], "")}</span>'
                      f'<span class="pt">{span2(fmt(p["tagline_en"]), fmt(L(p, "tagline", "zh")))}</span>'
                      f'<span class="pm">{span2(esc(p["company"]), esc(p.get("company_zh") or p["company"]))} · {span2(d_en(p["launched"]), d_zh(p["launched"]))} {badge(p)}</span></a>' for p in ps)
        cmp = (f'<h3 style="margin-top:12px">⚖️ {span2("Side by side", "并排对比")}</h3><div class="tip" style="margin-left:0">{span2("Swipe the table sideways; tap a name for the full explainer.", "左右滑动表格；点按名称查看完整解说。")}</div>' + compare_table(ps)) if c[0] in COMPARE and len(ps) > 1 else ""
        secs.append(f'<div class="card c-{c[0]}"><h2>{c[3]} {span2(c[1], c[2])}</h2><div class="small" style="margin-bottom:8px">{span2(c[4], c[5])}</div>{lst}{cmp}</div>')
    jump = "".join(f'<a class="pc c-{c[0]}" href="#cat-{c[0]}">{c[3]} {span2(c[1], c[2])}</a>' for c in CATS if any(p["category"] == c[0] for p in prods))
    foot = (f'<div class="card small">{span2("Explainers are written from the companies’ own pages and news reports. Claims only the company makes are marked as such. Last checked ", "解说依据公司官方页面和新闻报道撰写，只有公司自己说的内容会注明。最近核对于 ")}'
            f'{span2(d_en(max(p.get("checked", newest_date) for p in prods)), d_zh(max(p.get("checked", newest_date) for p in prods)))}.</div>')
    # Overview: one tile per kind of product, each opening its own sub-tab
    tiles = []
    for c in CATS:
        ps = sorted((p for p in prods if p["category"] == c[0]), key=latest, reverse=True)
        if not ps: continue
        names = ", ".join(p.get("short") or p["name"] for p in ps[:3])
        names_zh = "、".join(p.get("short_zh") or p.get("short") or p.get("name_zh") or p["name"] for p in ps[:3])
        tiles.append(f'<a class="ctile c-{c[0]}" href="#cat-{c[0]}" data-sub="{c[0]}"><span class="cte">{c[3]}</span><span class="ctn">{span2(c[1], c[2])}</span>'
                     f'<span class="ctc">{len(ps)}</span><span class="cts">{span2(esc(names), esc(names_zh))}</span></a>')
    subs = [("all", "🆕", "Overview", "总览",
             f'<div class="card"><h2>🆕 {span2("New in AI, explained", "AI 新品解说")}</h2>'
             f'<div class="small" style="margin-bottom:10px">{span2("New products, models, chips and programmes from your briefs and the wider news, each explained in plain words. Pick a topic above or below; tap any name for the details. Product names in the briefs are tappable too.", "来自你的简报和更广泛新闻的新产品、模型、芯片和计划，每一项都用浅白的话解说。在上方或下方选择主题，点按任何名称查看详情。简报里的产品名称也可以点按。")}</div>'
             f'{glance}</div>'
             f'<div class="card"><h2>🧭 {span2("Topics", "主题")}</h2><div class="ctiles">{"".join(tiles)}</div></div>'
             f'<div class="card"><h2>📆 {span2("The last 31 days", "最近 31 天")}</h2>{week_list(prods, end)}</div>'),
            ("time", "🗓️", "Timeline", "时间线",
             f'<div class="card"><h2>🗓️ {span2("Release timeline", "发布时间线")}</h2><div class="small" style="margin-bottom:6px">{span2("Each dot is a launch or big update. Tap a dot.", "每个点代表一次发布或重大更新。点按圆点查看。")}</div>{timeline_svg(prods, end)}{legend}</div>'),
            ("map", "🗺️", "Map", "地图",
             f'<div class="card"><h2>🗺️ {span2("Who is building what", "谁在做什么")}</h2><div class="small" style="margin-bottom:8px">{span2("Each row is a kind of product; each column is where its maker is based.", "每一行是一类产品，每一列是开发公司所在地区。")}</div>{landscape(prods)}</div>')]
    for c, sec in zip([c for c in CATS if any(p["category"] == c[0] for p in prods)], secs):
        subs.append((c[0], c[3], SUBNAME[c[0]][0], SUBNAME[c[0]][1], sec))
    count = {c[0]: sum(1 for p in prods if p["category"] == c[0]) for c in CATS}
    nav = "".join(f'<button type="button" class="sbn{" on" if i == 0 else ""}{" c-" + k if k in count else ""}" data-sub="{k}"><span class="sbe">{e}</span>{span2(en, zh)}</button>'
                  for i, (k, e, en, zh, _) in enumerate(subs))
    panes = "".join(f'<div class="subp{" on" if i == 0 else ""}" data-pane="{k}" id="sub-{k}">{h}</div>' for i, (k, e, en, zh, h) in enumerate(subs))
    tab = f'<div class="subnav" id="subnav">{nav}</div>{panes}{foot}'
    wk = sorted((p for p in prods if 0 <= (end - datetime.date.fromisoformat(latest(p))).days <= 7), key=latest, reverse=True)
    today = (f'<div class="card"><h2>🆕 {span2("New this week, explained", "本周新品解说")}</h2><div class="small" style="margin-bottom:8px">{span2("Tap a name to see what it is.", "点按名称了解它是什么。")}</div>'
             f'<div class="pcs">{"".join(chip(p) for p in wk[:10])}</div><label for="t7" class="go">{span2("See all " + str(len(prods)) + " explainers, the timeline and the map →", "查看全部 " + str(len(prods)) + " 项解说、时间线和地图 →")}</label></div>') if wk else ""
    sheets = "".join(sheet(p, by_id, ment, base, newest_id) for p in prods)
    tab_out = (f'<div class="card"><h2>🆕 {span2("New in AI, explained", "AI 新品解说")}</h2><div class="small">{span2(str(len(prods)) + " plain-word explainers with a release timeline and a map are on the latest edition. Tap a dotted name in this brief to open its explainer there.", "最新一期有 " + str(len(prods)) + " 项浅白解说、发布时间线和地图。点按本期中带虚线的名称即可打开对应解说。")}</div>'
               f'<a class="go" href="{base}/#new">{span2("Open the explainers →", "打开解说 →")}</a></div>')
    return {"tab": tab, "today": today, "sheets": sheets, "link": link, "tab_out": tab_out, "link_out": make_linker(prods, base)[0]}

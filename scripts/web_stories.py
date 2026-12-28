"""Google Web Stories (AMP stories) for recent notices: site/web-stories/<slug>/index.html + site/web-stories/index.html.

One story per recent job, result, admit card, answer key or admission notice (minor updates are skipped). Each story
gives the full answer inside the story itself, in English with Hindi under it (Google does not show "teaser" stories
that only send people elsewhere): cover, key facts, eligibility, fee, dates, how to apply / what to do, then a link
to the full page with the official links, and the WhatsApp channel.
Cover poster: site/notice/<slug>/story.jpg (720x960), drawn by scripts/og_card.mjs at deploy.
Usage: python scripts/web_stories.py
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = SITE / "web-stories"
SITE_URL = os.environ.get("SITE_URL", "https://sarkarichart.com")
WA = "https://whatsapp.com/channel/0029Vb9M2x930LKIvmiBrY2s"
TYPES = {"Job", "Result", "Admit card", "Answer key", "Admission"}
DAYS, MAX = 45, 200
TYPE_HI = {"Job": "नौकरी", "Result": "रिज़ल्ट", "Admit card": "एडमिट कार्ड", "Answer key": "आंसर की", "Admission": "प्रवेश"}
# page backgrounds: brand blue, red, deep green, ink; text is white on all (contrast well above 4.5:1)
BG = ["#1A3E8C", "#B3261E", "#1D5C3A", "#22201C"]
esc = html.escape


def S(x, n=110):
    """Plain text, trimmed to n characters at a word boundary."""
    s = re.sub(r"\s+", " ", str(x or "")).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


def rows_of(items, k_en="value_en", k_hi="value_hi", lab=True, n=4):
    out = []
    for x in items or []:
        if isinstance(x, dict):
            le, lh = S(x.get("label_en"), 40), S(x.get("label_hi") or x.get("label_en"), 40)
            ve, vh = S(x.get(k_en), 70), S(x.get(k_hi) or x.get(k_en), 70)
            if ve:
                out.append((f"{le}: {ve}" if lab and le else ve, f"{lh}: {vh}" if lab and lh else vh))
        elif x:
            out.append((S(x, 90), ""))
        if len(out) >= n:
            break
    return out


def page(pid, k, title_en, title_hi, lines):
    """One story page: a heading (EN + HI) and up to 4 lines (EN, with HI under each)."""
    li = "".join(f'<li><span class="e">{esc(e)}</span>' + (f'<span class="h">{esc(h)}</span>' if h and h != e else "") + "</li>"
                 for e, h in lines)
    return (f'<amp-story-page id="{pid}" auto-advance-after="9s"><amp-story-grid-layer template="fill"><div class="bg" style="background:{BG[k % len(BG)]}"></div></amp-story-grid-layer>'
            f'<amp-story-grid-layer template="vertical" class="pad"><p class="kick">SARKARICHART.COM</p><h2>{esc(title_en)}</h2>'
            + (f'<p class="hh">{esc(title_hi)}</p>' if title_hi else "") + f'<ul>{li}</ul></amp-story-grid-layer></amp-story-page>')


CSS = """
amp-story{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans","Noto Sans Devanagari",Arial,sans-serif;color:#fff}
.bg{width:100%;height:100%}
.pad{padding:56px 26px 40px;align-content:start;gap:12px}
.kick{margin:0;font-size:13px;font-weight:700;letter-spacing:.12em;color:#FFD400}
h1,h2{margin:0;line-height:1.15;font-weight:800}
h1{font-size:30px}
h2{font-size:28px}
.hh{margin:0;font-size:19px;font-weight:600;opacity:.92;line-height:1.35}
ul{list-style:none;margin:10px 0 0;padding:0;display:grid;gap:14px}
li{font-size:20px;line-height:1.35;font-weight:600;border-left:4px solid #FFD400;padding-left:12px}
li .h{display:block;font-size:16px;font-weight:500;opacity:.9;margin-top:3px}
.cov{align-content:start;padding:0 0 24px;gap:10px}
.cov h1,.cov .tag{margin-left:18px;margin-right:18px}
.cov h1{font-size:23px}
.cov .tag{margin:0;display:inline-block;width:max-content;background:#FFD400;color:#111;font-size:14px;font-weight:800;padding:5px 10px;border-radius:4px}
.cov .sub{margin:0;font-size:17px;opacity:.95;line-height:1.35}
.end{align-content:center;text-align:center;gap:14px}
.end p{margin:0;font-size:19px;line-height:1.4}
"""

HEAD = """<!doctype html>
<html amp lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<link rel="canonical" href="{url}">
<meta name="viewport" content="width=device-width,minimum-scale=1,initial-scale=1">
<meta name="description" content="{desc}">
<script async src="https://cdn.ampproject.org/v0.js"></script>
<script async custom-element="amp-story" src="https://cdn.ampproject.org/v0/amp-story-1.0.js"></script>
<style amp-boilerplate>body{{-webkit-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-moz-animation:-amp-start 8s steps(1,end) 0s 1 normal both;-ms-animation:-amp-start 8s steps(1,end) 0s 1 normal both;animation:-amp-start 8s steps(1,end) 0s 1 normal both}}@-webkit-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}@-moz-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}@-ms-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}@-o-keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}@keyframes -amp-start{{from{{visibility:hidden}}to{{visibility:visible}}}}</style><noscript><style amp-boilerplate>body{{-webkit-animation:none;-moz-animation:none;-ms-animation:none;animation:none}}</style></noscript>
<style amp-custom>{css}</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
"""


def notices():
    items = []
    cut = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)).isoformat()
    for f in (ROOT / "data" / "notices").glob("*.json"):
        n = json.loads(f.read_text(encoding="utf-8"))
        c, pg = n.get("card") or {}, n.get("page") or {}
        if n.get("status") != "approved" or not n.get("slug") or c.get("type", "Job") not in TYPES or not pg.get("h1_en"):
            continue
        if (n.get("published_at") or "") < cut or not (SITE / "notice" / n["slug"] / "index.html").exists():
            continue
        items.append(n)
    items.sort(key=lambda n: n.get("published_at") or "", reverse=True)
    return items[:MAX]


def story(n):
    c, pg, slug = n.get("card") or {}, n.get("page") or {}, n["slug"]
    typ = c.get("type", "Job")
    t_en, t_hi = S(pg.get("h1_en"), 90), S(pg.get("h1_hi") or "", 90)
    url, notice = f"{SITE_URL}/web-stories/{slug}/", f"{SITE_URL}/notice/{slug}/"
    poster = f"{SITE_URL}/notice/{slug}/story.jpg"
    sum_en = S(c.get("summary_en") or pg.get("intro_en"), 160)
    sum_hi = S(c.get("summary_hi") or pg.get("intro_hi"), 150)
    pages, k = [], 0
    # 1. cover: the portrait share card, then the type and headline under it
    pages.append(
        f'<amp-story-page id="cover"><amp-story-grid-layer template="fill"><div class="bg" style="background:#111"></div></amp-story-grid-layer>'
        f'<amp-story-grid-layer template="vertical" class="cov"><amp-img src="{poster}" width="720" height="960" layout="responsive" alt="{esc(t_en)}"></amp-img>'
        f'<p class="tag">{esc(typ.upper())} · {esc(TYPE_HI.get(typ, ""))}</p><h1>{esc(t_en)}</h1></amp-story-grid-layer></amp-story-page>')
    # 2. key facts
    facts = rows_of(pg.get("rows"), n=4)
    if facts:
        k += 1; pages.append(page("facts", k, "Key facts", "मुख्य जानकारी", facts))
    # 3. what it means (summary in Hindi for Hindi readers)
    if sum_hi:
        k += 1; pages.append(page("about", k, "In short", "संक्षेप में", [(sum_en, sum_hi)]))
    # 4. eligibility: age and qualification
    elig = rows_of((pg.get("eligibility") or []) + [x for x in (pg.get("age") or []) if "max" in str(x.get("label_en", "")).lower() or "min" in str(x.get("label_en", "")).lower()], n=4)
    if elig:
        k += 1; pages.append(page("elig", k, "Who can apply", "कौन आवेदन कर सकता है", elig))
    # 5. fee
    fees = [(f'{S(x.get("cat_en"), 50)}: {S(x.get("amount"), 30)}', f'{S(x.get("cat_hi") or x.get("cat_en"), 50)}: {S(x.get("amount"), 30)}')
            for x in (pg.get("fees") or []) if isinstance(x, dict) and x.get("amount")][:4]
    if fees:
        k += 1; pages.append(page("fee", k, "Application fee", "आवेदन शुल्क", fees))
    # 6. dates
    dates = rows_of(pg.get("dates"), n=4)
    if dates:
        k += 1; pages.append(page("dates", k, "Important dates", "महत्वपूर्ण तिथियाँ", dates))
    # 7. how to apply / download / check
    how_en = [S(x, 100) for x in (pg.get("how_en") or [])][:3]
    how_hi = [S(x, 100) for x in (pg.get("how_hi") or [])][:3]
    if how_en:
        k += 1
        h_en, h_hi = {"Job": ("How to apply", "आवेदन कैसे करें"), "Admission": ("How to apply", "आवेदन कैसे करें")}.get(typ, ("How to check", "कैसे देखें"))
        pages.append(page("how", k, h_en, h_hi, [(e, how_hi[i] if i < len(how_hi) else "") for i, e in enumerate(how_en)]))
    # 8. last page: full details and official links on our page; alerts on WhatsApp
    k += 1
    pages.append(
        f'<amp-story-page id="end"><amp-story-grid-layer template="fill"><div class="bg" style="background:{BG[k % len(BG)]}"></div></amp-story-grid-layer>'
        f'<amp-story-grid-layer template="vertical" class="pad end"><p class="kick">SARKARICHART.COM</p><h2>Official notice and apply link</h2>'
        f'<p>All details, the official PDF and the official website link are on our page.</p>'
        f'<p class="hh">पूरी जानकारी, आधिकारिक PDF और आधिकारिक वेबसाइट का लिंक हमारे पेज पर है।</p>'
        f'<p>Free alerts for every new notice: join our WhatsApp channel.</p></amp-story-grid-layer>'
        f'<amp-story-page-outlink layout="nodisplay" cta-image="{SITE_URL}/sarkarichart-logo-96.png"><a href="{notice}">Full details</a></amp-story-page-outlink></amp-story-page>')
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": t_en, "image": [poster], "mainEntityOfPage": url,
          "datePublished": n.get("published_at"), "dateModified": n.get("published_at"),
          "publisher": {"@type": "Organization", "name": "SarkariChart", "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/sarkarichart-logo-96.png"}}}
    head = HEAD.format(title=esc(t_en + " | SarkariChart"), url=url, desc=esc(sum_en), css=CSS, ld=json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))
    body = (f'<amp-story standalone title="{esc(t_en)}" publisher="SarkariChart" publisher-logo-src="{SITE_URL}/sarkarichart-logo-96.png" '
            f'poster-portrait-src="{poster}">' + "".join(pages) + "</amp-story>\n</body>\n</html>\n")
    return head + body


def index(items):
    cards = "".join(f'<li><a href="/web-stories/{n["slug"]}/"><img src="/notice/{n["slug"]}/story.jpg" width="180" height="240" loading="lazy" alt="">'
                    f'<span>{esc(S((n.get("page") or {}).get("h1_en"), 80))}</span></a></li>' for n in items)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Govt Job Web Stories: Jobs, Results, Admit Cards | SarkariChart</title>
<meta name="description" content="Quick visual stories for the latest government jobs, results, admit cards and answer keys, from official notices.">
<link rel="canonical" href="{SITE_URL}/web-stories/"><link rel="icon" href="/favicon.ico">
<style>body{{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Noto Sans Devanagari",sans-serif;background:#fff;color:#22201C}}
main{{max-width:64rem;margin:0 auto;padding:24px 16px 48px}}h1{{font-size:1.6rem;margin:0 0 6px}}p{{color:#666;margin:0 0 20px}}
ul{{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:16px}}
a{{color:inherit;text-decoration:none;display:grid;gap:8px}}img{{width:100%;height:auto;aspect-ratio:3/4;object-fit:cover;border-radius:12px;background:#eee}}
span{{font-size:.9rem;font-weight:600;line-height:1.3}}.home{{display:inline-block;margin-bottom:16px;color:#1A3E8C}}
@media (prefers-color-scheme:dark){{body{{background:#1C1B1A;color:#ECEAE4}}p{{color:#A29E96}}.home{{color:#8FB0FF}}img{{background:#262522}}}}</style>
</head><body><main><a class="home" href="/">← SarkariChart</a><h1>Web Stories</h1><p>The latest jobs, results and admit cards in a quick swipe.</p><ul>{cards}</ul></main></body></html>
"""


def main():
    items = notices()
    keep = {n["slug"] for n in items}
    if OUT.exists():   # stories of notices that aged out or were removed
        for d in OUT.iterdir():
            if d.is_dir() and d.name not in keep:
                shutil.rmtree(d)
    for n in items:
        d = OUT / n["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(story(n), encoding="utf-8")
    (OUT / "index.html").write_text(index(items), encoding="utf-8")
    print(f"web stories: {len(items)}")


if __name__ == "__main__":
    main()

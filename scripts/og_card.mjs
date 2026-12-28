// Share images for every notice: site/notice/<slug>/og.png (English) and og-hi.png (Hindi), from og.json (written
// by scripts/pages.py), plus the brand card site/og.png. 1200x675, big bold bands: brand + our logo · tags ·
// organisation logo + name · post/exam line · headline · call to action. Shown as the link preview on
// WhatsApp/Telegram/X and posted to the Telegram channel. Usage: node scripts/og_card.mjs [siteDir]
import { chromium } from "playwright";
import { createHash } from "node:crypto";
import { writeFileSync as _wf } from "node:fs";
import { readdirSync, existsSync, readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const SITE = process.argv[2] || "site";
const HERE = dirname(fileURLToPath(import.meta.url));
const ORG = join(HERE, "..", "assets", "org");
const b64 = p => readFileSync(p).toString("base64");
const FONT = f => b64(join(HERE, "fonts", f));
const P7 = FONT("poppins-latin-700-normal.woff2"), P9 = FONT("poppins-latin-900-normal.woff2"), D9 = FONT("noto-sans-devanagari-devanagari-900-normal.woff2");
// our logo exactly as provided
const LOGO = b64(join(SITE, "sarkarichart-logo.png"));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const logoCache = {};
const orgLogo = k => k && existsSync(join(ORG, k + ".png")) ? (logoCache[k] ??= b64(join(ORG, k + ".png"))) : "";

function card(t, o, hi) {
  const ol = orgLogo(o.logo);
  const posts = o.posts ? `&nbsp;–&nbsp;<span class="y">${o.posts.toLocaleString("en-IN")} ${hi ? "पद" : (o.posts === 1 ? "Post" : "Posts")}</span>` : "";
  const exam = t.exam ? `&nbsp;·&nbsp;<span class="y">${hi ? "परीक्षा" : "Exam"} ${esc(t.exam)}</span>` : "";
  const line = (t.line ? `<span class="t">${esc(t.line)}</span>` : "") + posts + exam;
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:P;src:url(data:font/woff2;base64,${P7})}
@font-face{font-family:P9;src:url(data:font/woff2;base64,${P9})}
@font-face{font-family:D;src:url(data:font/woff2;base64,${D9})}
*{box-sizing:border-box;margin:0}
body{width:1200px;height:675px;font-family:P,D,sans-serif;font-weight:800;background:#fff;position:relative;overflow:hidden}
.b{position:absolute;left:0;width:1200px;display:flex;align-items:center;white-space:nowrap}
.b1,.b2{justify-content:space-around;color:#fff}
.b1{top:0;height:100px;background:#1A3E8C;font-size:72px;letter-spacing:2px;-webkit-mask:radial-gradient(circle 90px at 600px 98px,transparent 99%,#000 100%)}
.b2{top:100px;height:96px;background:#D32F2F;border-bottom:6px solid #fff;-webkit-mask:radial-gradient(circle 90px at 600px -2px,transparent 99%,#000 100%)}
.h{width:420px;text-align:center;display:block;overflow:hidden}
.b2 .h{font-size:${hi ? 46 : 42}px}
.logo{position:absolute;left:520px;top:18px;width:160px;height:160px}
.w{top:202px;height:205px;justify-content:center;gap:40px;padding:0 40px}
.olimg{width:190px;height:190px;object-fit:contain;flex:none}
.org{font-family:P9,D,sans-serif;font-weight:900;font-size:${hi ? 176 : 215}px;color:#7B1113;letter-spacing:2px;line-height:1.15;-webkit-text-stroke:3px #7B1113;${hi ? "padding-top:18px;" : ""}}
.b3{top:410px;height:84px;background:#D32F2F;color:#fff;font-size:${hi ? 52 : 50}px;justify-content:center;padding:0 30px}
.b3 .y{color:#FFD400}
.b4{top:494px;height:112px;background:#FFD400;color:#111;font-size:${hi ? 86 : 82}px;justify-content:center;padding:0 30px}
.b5{top:606px;height:69px;background:#1A3E8C;color:#fff;font-size:42px;justify-content:center;letter-spacing:1px;padding:0 30px}
</style></head><body>
<div class="b b1"><span class="h">${hi ? "सरकारी" : "SARKARI"}</span><span class="h">${hi ? "चार्ट" : "CHART"}</span></div>
<div class="b b2"><span class="h"><span class="fit" data-max="370">${esc(t.tagL)}</span></span><span class="h"><span class="fit" data-max="370">${esc(t.tagR)}</span></span></div>
<img class="logo" src="data:image/png;base64,${LOGO}" alt="">
<div class="b w">${ol ? `<img class="olimg" src="data:image/png;base64,${ol}" alt="">` : ""}<div class="org fit" data-max="${ol ? 870 : 1100}">${esc(t.org)}</div></div>
<div class="b b3"><div class="fit" data-max="1140">${line}</div></div>
<div class="b b4"><div class="fit" data-max="1140">${esc(t.headline)}</div></div>
<div class="b b5"><div class="fit" data-max="1140">${esc(t.cta)}</div></div>
<script>
// shrink any text that would not fit its band (never grow)
for (const e of document.querySelectorAll(".fit")) {
  const max = +e.dataset.max || e.clientWidth || 400;
  e.style.display = "inline-block";
  let s = parseFloat(getComputedStyle(e).fontSize);
  while (e.scrollWidth > max && s > 18) { s -= 2; e.style.fontSize = s + "px"; }
}
</script></body></html>`;
}

// Portrait cover for the Web Story (720x960, 3:4): brand band, our logo, organisation, post line, headline, swipe hint
function poster(t, o) {
  const ol = orgLogo(o.logo);
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:P;src:url(data:font/woff2;base64,${P7})}
@font-face{font-family:P9;src:url(data:font/woff2;base64,${P9})}
@font-face{font-family:D;src:url(data:font/woff2;base64,${D9})}
*{box-sizing:border-box;margin:0}
body{width:720px;height:960px;font-family:P,D,sans-serif;font-weight:800;background:#fff;position:relative;overflow:hidden;display:flex;flex-direction:column}
.top{height:150px;background:#1A3E8C;color:#fff;display:flex;align-items:center;justify-content:center;gap:22px;font-size:54px;letter-spacing:2px}
.top img{width:112px;height:112px}
.tag{background:#D32F2F;color:#fff;font-size:34px;text-align:center;padding:14px 20px}
.org{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;padding:20px 30px;text-align:center}
.org img{width:170px;height:170px;object-fit:contain}
.on{font-family:P9,D,sans-serif;font-weight:900;font-size:120px;color:#7B1113;line-height:1.05}
.line{font-size:36px;color:#22201C;line-height:1.2}
.head{background:#FFD400;color:#111;font-size:58px;line-height:1.12;text-align:center;padding:24px 26px}
.cta{background:#1A3E8C;color:#fff;font-size:30px;text-align:center;padding:20px;letter-spacing:1px}
</style></head><body>
<div class="top"><img src="data:image/png;base64,${LOGO}" alt=""><span>SARKARI CHART</span></div>
<div class="tag">${esc(t.tagL)} · ${esc(t.tagR)}</div>
<div class="org">${ol ? `<img src="data:image/png;base64,${ol}" alt="">` : ""}<div class="on fit" data-max="660">${esc(t.org)}</div><div class="line">${esc(t.line)}</div></div>
<div class="head">${esc(t.headline)}</div>
<div class="cta">SWIPE FOR FULL DETAILS ↑</div>
<script>for (const e of document.querySelectorAll(".fit")) { e.style.display="inline-block"; let s=parseFloat(getComputedStyle(e).fontSize); while (e.scrollWidth>(+e.dataset.max) && s>30) { s-=4; e.style.fontSize=s+"px"; } }</script>
</body></html>`;
}

const BRAND = {
  en: { org: "", tagL: "JOBS | ADMIT CARDS", tagR: "RESULTS | ANSWER KEYS", line: "Every official notice, clean and on time", headline: "Govt Jobs · Exams · Results", cta: "SARKARICHART.COM" },
  hi: { org: "", tagL: "नौकरी | एडमिट कार्ड", tagR: "रिज़ल्ट | आंसर की", line: "हर आधिकारिक सूचना, साफ़ और समय पर", headline: "सरकारी नौकरी · परीक्षा · रिज़ल्ट", cta: "SARKARICHART.COM" },
};

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
const page = await browser.newPage({ viewport: { width: 1200, height: 675 } });
async function shot(html, path) {
  await page.setContent(html, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path });
}
const ppage = await browser.newPage({ viewport: { width: 720, height: 960 } });
async function shotPortrait(html, path) {
  await ppage.setContent(html, { waitUntil: "load" });
  await ppage.evaluate(() => document.fonts.ready);
  await ppage.screenshot({ path, type: "jpeg", quality: 82 });
}
await shot(card({ ...BRAND.en, org: "सरकारी चार्ट" }, {}, false), join(SITE, "og.png"));
const dir = join(SITE, "notice");
let made = 0;
for (const slug of existsSync(dir) ? readdirSync(dir) : []) {
  const f = join(dir, slug, "og.json");
  if (!existsSync(f)) continue;
  const o = JSON.parse(readFileSync(f, "utf8"));
  if (!o.en) continue;               // og.json from before the new cards: rewritten by pages.py on its next run
  const hf = join(dir, slug, ".oghash"), h = createHash("sha1").update("og2" + readFileSync(f, "utf8")).digest("hex");
  const sp = join(dir, slug, "story.jpg");
  if (existsSync(hf) && readFileSync(hf, "utf8") === h && existsSync(join(dir, slug, "og.png")) && existsSync(join(dir, slug, "og-hi.png"))) {
    if (!existsSync(sp)) { try { await shotPortrait(poster(o.en, o), sp); made++; } catch (e) { console.log("story poster failed", slug, e.message); } }
    continue;
  }
  try {
    await shot(card(o.en, o, false), join(dir, slug, "og.png"));
    await shot(card(o.hi, o, true), join(dir, slug, "og-hi.png"));
    await shotPortrait(poster(o.en, o), sp);
    _wf(hf, h);
    made++;
  } catch (e) { console.log("og failed", slug, e.message); }
}
console.log("share cards:", made);
await browser.close();

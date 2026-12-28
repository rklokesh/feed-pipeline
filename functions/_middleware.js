// One address for everyone: www.sarkarichart.com and the old sarkarichart.pages.dev go to https://sarkarichart.com (same path).
// Every HTML page also gets the Google AdSense account tag (site ownership for AdSense), added here so no page can miss it.
// The AdSense script loads on every page; it shows nothing until Google approves the site, and Auto ads stay OFF
// in AdSense, so ads only ever appear in our own labelled ad spaces (switched on with class "ads-on").
const ADSENSE = '<meta name="google-adsense-account" content="ca-pub-5256689538076298">' +
  '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5256689538076298" crossorigin="anonymous"></script>';
export async function onRequest({ request, next }) {
  const url = new URL(request.url);
  if (url.hostname === "www.sarkarichart.com" || url.hostname === "sarkarichart.pages.dev") {
    url.hostname = "sarkarichart.com";
    url.protocol = "https:";
    return Response.redirect(url.toString(), 301);
  }
  const res = await next();
  if (!(res.headers.get("content-type") || "").includes("text/html")) return res;
  // Web Stories are AMP pages: AMP allows no outside scripts, so they get no AdSense tag
  if (/^\/web-stories\/[^/]+\/?$/.test(url.pathname) && url.pathname !== "/web-stories/") return res;
  return new HTMLRewriter().on("head", { element(e) { e.append(ADSENSE, { html: true }); } }).transform(res);
}

"""Moneycontrol helpers: headlines for each stock and the daily 'Stocks to Watch' picks.
Everything here is best effort and never stops the BSE part from working."""
import html, re
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
FEEDS = ("latestnews", "buzzingstocks", "marketreports", "business")
DROP = {"limited", "ltd", "the"}
TAIL = {"company", "corporation", "corp", "co"}
GENERIC = {"india", "indian", "bank", "power", "energy", "steel", "finance", "industries", "global",
           "international", "capital", "technologies", "services", "motors", "pharma", "foods", "infra"}
NOT_TICKERS = {"BSE", "NSE", "SEBI", "RBI", "IPO", "FII", "DII", "GST", "CEO", "CFO", "AGM", "EGM", "PAT",
               "GDP", "USD", "INR", "ETF", "SIP", "NCD", "QIP", "OFS", "LOA", "LOI", "EPC", "EBITDA",
               "NCLT", "MSME", "GIFT", "NIFTY", "SENSEX", "SME", "PSU", "PSB", "CPI", "WPI", "LIVE", "IST",
               "MPC", "ESOP", "THE", "AND", "FOR", "NEW", "ALL", "ONE", "TOP"}
OLD = datetime.min.replace(tzinfo=IST)


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def norm(s):
    s = html.unescape(s or "").lower().replace("&", " and ")
    return " ".join(w for w in re.sub(r"[^a-z0-9]+", " ", s).split() if w not in DROP)


def phrases(names):
    """{symbol: company name} -> {normalised phrase: symbol}, plain symbols first."""
    out = {}
    for sym in sorted(names, key=lambda s: ("-" in s, s)):
        n = norm(names[sym])
        w = n.split()
        for p in (n, " ".join(w[:-1]) if len(w) >= 2 and w[-1] in TAIL else ""):
            if len(p) >= 5 and p not in GENERIC and p not in out:
                out[p] = sym
    return out


def spot(blocks, idx, symbols):
    """Find companies named in text blocks -> {symbol: (phrase used, block number)}."""
    found = {}
    for i, b in enumerate(blocks):
        nb, hit = f" {norm(b)} ", {}
        for p, s in idx.items():
            if f" {p} " in nb:
                hit[p] = s
        for p in list(hit):  # when one phrase sits inside another, keep the longer
            if any(p != q and f" {p} " in f" {q} " for q in hit):
                del hit[p]
        for p, s in hit.items():
            found.setdefault(s, (p, i))
        for t in re.findall(r"\b[A-Z][A-Z0-9&]{2,}\b", b):
            if t in symbols and t not in NOT_TICKERS:
                found.setdefault(t, (t, i))
    return found


def blocks(page):
    """Text of the article body: paragraphs and headings inside the main container."""
    m = re.search(r'<div[^>]*(?:id="contentdata"|class="[^"]*arti-flow)[^>]*>|<article\b[^>]*>', page)
    if m:
        seg, depth, tags, floor = page[m.start():], 0, "p|h2|h3|h4|li", 4
        for t in re.finditer(r"<(/?)(div|article)\b", seg):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                seg = seg[:t.end()]
                break
    else:  # layout not recognised: only long paragraphs, which sidebars rarely have
        seg, tags, floor = page, "p", 40
    out = [clean(b) for b in re.findall(rf"<(?:{tags})\b[^>]*>(.*?)</(?:{tags})>", seg, re.S | re.I)]
    return [b for b in out if len(b) >= floor]


def snippet(bl, i):
    t = bl[i]
    if len(t) < 80 and i + 1 < len(bl):
        t += " " + bl[i + 1]
    return t[:300]


def headlines(get):
    items = []
    for f in FEEDS:
        try:
            root = ET.fromstring(get(f"https://www.moneycontrol.com/rss/{f}.xml").content)
        except Exception:
            continue
        for it in root.iter("item"):
            try:
                p = parsedate_to_datetime(it.findtext("pubDate")).astimezone(IST)
            except Exception:
                p = None
            items.append({"t": clean(it.findtext("title")), "u": (it.findtext("link") or "").strip(), "p": p})
    if not items:
        raise RuntimeError("no news feed could be read")
    return items


def news_for(labels, symbol, heads, n=2):
    ps = set()
    for x in labels:
        ps |= set(phrases({symbol: x or ""}))
    out = []
    for h in sorted(heads, key=lambda h: h["p"] or OLD, reverse=True):
        t = f" {norm(h['t'])} "
        hit = any(f" {p} " in t for p in ps) or (len(symbol) >= 3 and re.search(rf"\b{re.escape(symbol)}\b", h["t"]))
        if hit and h["u"].startswith("https://") and h["u"] not in [o["u"] for o in out]:
            out.append({"t": h["t"], "u": h["u"]})
        if len(out) == n:
            break
    return out


def find_article(get, heads):
    pool = [h for h in heads if re.search(r"stocks? to watch", h["t"], re.I) and h["u"].startswith("https://")]
    if pool:
        h = max(pool, key=lambda h: h["p"] or OLD)
        return h["t"], h["u"], h["p"]
    page = get("https://www.moneycontrol.com/news/business/markets/").text
    m = re.search(r'href="(https://www\.moneycontrol\.com/news/[^"]*stocks-to-watch[^"]*)"', page)
    if not m:
        raise RuntimeError("could not find a Stocks to Watch article")
    return None, m.group(1), None


def picks(get, heads, names, mis):
    title, url, pub = find_article(get, heads)
    page = get(url).text
    if not title:
        m = re.search(r"<title>(.*?)</title>", page, re.S | re.I)
        title = clean(m.group(1)) if m else "Stocks to Watch"
    bl = blocks(page)
    if not bl:
        raise RuntimeError("article text not found, the page layout may have changed")
    found = spot(bl, phrases(names), set(names))
    items = [{"symbol": s, "name": names[s].title(), "mis": mis[s], "match": ph, "text": snippet(bl, i)}
             for s, (ph, i) in sorted(found.items(), key=lambda kv: kv[1][1]) if s in mis]
    return {"title": title, "url": url, "published": pub.isoformat(timespec="minutes") if pub else None,
            "mentioned": len(found), "items": items}

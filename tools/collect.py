#!/usr/bin/env python3
"""Collect recent headlines from the RSS and Atom feeds in data/sources.json.

Run by the "Collect news candidates" GitHub Action every morning. It only writes
data/candidates.json and data/feed-status.json. It never publishes anything: the
curator (a scheduled Claude task) decides what is verified and summarised.

Polite by design: it obeys robots.txt, sends conditional requests (ETag and
Last-Modified), waits between feeds and keeps only a short excerpt of each item.
Standard library only, so the Action needs no installs.
"""
import datetime as dt
import email.utils
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = "NamelaNewsBot/1.0 (+https://namela.org/news/; admin@namela.org)"
WINDOW_DAYS = 10
MAX_CANDIDATES = 300
SAST = dt.timezone(dt.timedelta(hours=2))

# Words that suggest an item is relevant to a Namela category. Matching is
# deliberately broad: the curator makes the final decision.
KEYWORDS = {
    "ngo": ["npo", "ngo", "non-profit", "nonprofit", "civil society", "social development", "pbo", "18a",
            "early childhood", "ecd", "community development", "volunteer", "charity", "charities"],
    "education": ["school", "learner", "matric", "nsc", "teacher", "university", "universities", "tvet",
                  "college", "curriculum", "education", "umalusi", "admission", "literacy", "numeracy"],
    "youth": ["youth", "young people", "children", "learners", "neet", "career guidance",
              "subject choice", "student"],
    "bursaries": ["bursary", "bursaries", "nsfas", "scholarship", "student funding", "funza lushaka",
                  "study grant", "financial aid"],
    "funding": ["grant", "funding", "call for proposals", "lotteries", "csi", "donor", "donors",
                "fund", "philanthrop"],
    "careers": ["learnership", "internship", "apprentice", "seta", "skills", "unemployment", "jobs",
                "employment", "graduate programme", "labour market", "entrepreneur"],
    "digital": ["digital", "connectivity", "broadband", "internet", "data costs", "edtech", "coding",
                "artificial intelligence", "AI", "online learning", "devices", "wi-fi", "wifi"],
}
TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_)")


def now():
    return dt.datetime.now(SAST)


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save(name, doc):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")


def canonical(url):
    p = urllib.parse.urlsplit(url.strip())
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not TRACKING.match(k)]
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path, urllib.parse.urlencode(q), ""))


def text(s, limit=None):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    if limit and len(s) > limit:
        s = s[: limit - 1].rsplit(" ", 1)[0] + "…"
    return s


def parse_date(value):
    if not value:
        return None
    value = value.strip()
    try:
        d = email.utils.parsedate_to_datetime(value)
    except (TypeError, ValueError):
        try:
            d = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(SAST)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def child(el, name):
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def parse_feed(body):
    root = ET.fromstring(body)
    out = []
    if local(root.tag) == "feed":  # Atom
        for e in root:
            if local(e.tag) != "entry":
                continue
            link = ""
            for c in e:
                if local(c.tag) == "link" and c.get("rel", "alternate") == "alternate":
                    link = c.get("href", "")
            date = child(e, "published") if child(e, "published") is not None else child(e, "updated")
            summ = child(e, "summary") if child(e, "summary") is not None else child(e, "content")
            out.append({"title": text(getattr(child(e, "title"), "text", "")), "url": link,
                        "date": parse_date(getattr(date, "text", "")),
                        "excerpt": text(getattr(summ, "text", ""), 280)})
    else:  # RSS 2.0 and RDF
        for e in root.iter():
            if local(e.tag) != "item":
                continue
            link = getattr(child(e, "link"), "text", "") or getattr(child(e, "guid"), "text", "")
            date = child(e, "pubDate") if child(e, "pubDate") is not None else child(e, "date")
            out.append({"title": text(getattr(child(e, "title"), "text", "")), "url": (link or "").strip(),
                        "date": parse_date(getattr(date, "text", "")),
                        "excerpt": text(getattr(child(e, "description"), "text", ""), 280)})
    return out


def allowed(url, cache):
    p = urllib.parse.urlsplit(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in cache:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError as e:
            rp.parse([] if e.code in (404, 410) else ["User-agent: *", "Disallow: /"])
        except Exception:  # noqa: BLE001  robots.txt unreachable: be cautious
            rp.parse(["User-agent: *", "Disallow: /"])
        cache[base] = rp
    return cache[base].can_fetch(UA, url)


PATTERNS = {c: re.compile(r"\b(" + "|".join(re.escape(w.strip()) for w in words) + r")", re.I)
            for c, words in KEYWORDS.items()}


def categorise(item):
    hay = f"{item['title']} {item['excerpt']}"
    return [c for c, rx in PATTERNS.items() if rx.search(hay)]


def main():
    sources = [s for s in load("sources.json", {}).get("sources", [])
               if s.get("status") == "active" and s.get("method") == "rss" and s.get("feed")]
    status = load("feed-status.json", {"feeds": {}})
    feeds = status.setdefault("feeds", {})
    previous = load("candidates.json", {}).get("items", [])
    cutoff = now() - dt.timedelta(days=WINDOW_DAYS)
    robots = {}
    found = {}

    for item in previous:  # keep earlier finds that are still inside the window
        d = parse_date(item.get("published"))
        if d and d >= cutoff:
            found[item["url"]] = item

    for src in sources:
        sid, feed = src["id"], src["feed"]
        st = feeds.setdefault(sid, {})
        st["lastAttempt"] = now().isoformat(timespec="seconds")
        if not allowed(feed, robots):
            st.update(status="robots_disallowed", error="robots.txt does not allow this feed")
            continue
        headers = {"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"}
        if st.get("etag"):
            headers["If-None-Match"] = st["etag"]
        if st.get("lastModified"):
            headers["If-Modified-Since"] = st["lastModified"]
        try:
            with urllib.request.urlopen(urllib.request.Request(feed, headers=headers), timeout=30) as r:
                body = r.read(5_000_000)
                st["etag"] = r.headers.get("ETag")
                st["lastModified"] = r.headers.get("Last-Modified")
            entries = parse_feed(body)
            kept = 0
            for e in entries:
                if not e["url"].startswith("https://") or not e["title"] or not e["date"] or e["date"] < cutoff:
                    continue
                cats = categorise(e)
                if not cats:
                    continue
                url = canonical(e["url"])
                found[url] = {"source": sid, "publisher": src["name"], "title": e["title"], "url": url,
                              "published": e["date"].isoformat(timespec="minutes"), "excerpt": e["excerpt"],
                              "categories": cats, "geo": src.get("geo"), "tier": src.get("tier")}
                kept += 1
            st.update(status="ok", lastSuccess=now().isoformat(timespec="seconds"), items=len(entries), kept=kept, error=None)
        except urllib.error.HTTPError as e:
            if e.code == 304:
                st.update(status="ok", lastSuccess=now().isoformat(timespec="seconds"), error=None, notModified=True)
            else:
                st.update(status="error", error=f"HTTP {e.code}")
        except ET.ParseError as e:
            st.update(status="error", error=f"not a valid feed ({e})")
        except Exception as e:  # noqa: BLE001
            st.update(status="error", error=f"{type(e).__name__}: {str(e)[:150]}")
        time.sleep(2)

    items = sorted(found.values(), key=lambda i: i["published"], reverse=True)[:MAX_CANDIDATES]
    save("candidates.json", {"collected": now().isoformat(timespec="seconds"), "windowDays": WINDOW_DAYS,
                             "note": "Written by the collector GitHub Action. Unverified leads for the curator; never shown on the website.",
                             "items": items})
    save("feed-status.json", status)
    ok = sum(1 for s in sources if feeds.get(s["id"], {}).get("status") == "ok")
    print(f"{len(items)} candidates; {ok} of {len(sources)} feeds ok")
    for s in sources:
        f = feeds.get(s["id"], {})
        if f.get("status") != "ok":
            print(f"  {s['id']}: {f.get('status')} {f.get('error') or ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Check the Namela news data before it is pushed.

Run from the repository root:  python3 tools/validate.py
Exit code 0 means every check passed. Never push when it reports an error:
the website keeps showing the last good version only if bad data never reaches main.
"""
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")

CATEGORIES = ["ngo", "education", "youth", "bursaries", "funding", "careers", "digital"]
GEO = {"ZA", "ZA-FS", "SADC", "Africa", "International"}
STATUS = {"active", "corrected", "archived", "expired", "withdrawn", "source_unavailable"}
SHOWN = {"active", "corrected"}
METHOD = {"ai", "manual", "deterministic"}
AUDIENCE = {"learners", "students", "parents", "educators", "youth", "jobseekers", "ngos", "ecd", "funders", "community"}
ID = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?\+02:00$")
FIELDS = ["id", "headline", "originalHeadline", "publisher", "source", "url", "published", "eventDate",
          "added", "checked", "category", "categories", "geo", "audience", "summary", "action",
          "deadline", "radar", "status", "correction", "method", "also"]
MAX_AGE_DAYS = 30   # normal limit: older items leave latest.json
HARD_AGE_DAYS = 45  # absolute limit, even when the feed would otherwise run short
MAX_ITEMS = 60

errors, warnings = [], []


def err(msg):
    errors.append(msg)


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        err(f"{os.path.relpath(path, ROOT)}: missing")
    except Exception as e:  # noqa: BLE001
        err(f"{os.path.relpath(path, ROOT)}: not valid JSON ({e})")
    return None


def date(value):
    return dt.date.fromisoformat(value)


def sentences(text):
    return len(re.findall(r"[.!?](?:\s|$)", text.strip()))


def check_item(it, where, source_ids, today):
    p = f"{where} {it.get('id', '?')}"
    if not isinstance(it, dict):
        err(f"{where}: item is not an object")
        return
    for k in FIELDS:
        if k not in it:
            err(f"{p}: missing field '{k}' (use null when unknown)")
    extra = set(it) - set(FIELDS)
    if extra:
        err(f"{p}: unknown fields {sorted(extra)}")
    if not ID.match(str(it.get("id", ""))):
        err(f"{p}: id must look like YYYY-MM-DD-short-name")
    for k in ("headline", "originalHeadline", "publisher", "summary"):
        if not isinstance(it.get(k), str) or not it.get(k, "").strip():
            err(f"{p}: '{k}' must be non-empty text")
    for k in ("headline", "originalHeadline", "publisher", "summary", "action", "correction"):
        v = it.get(k)
        if isinstance(v, str) and ("<" in v or ">" in v):
            err(f"{p}: '{k}' must not contain < or >")
        if isinstance(v, str) and ("—" in v or "–" in v):
            err(f"{p}: '{k}' uses an em or en dash; use commas, colons or full stops")
    if isinstance(it.get("headline"), str) and len(it["headline"]) > 110:
        err(f"{p}: headline longer than 110 characters")
    s = it.get("summary") or ""
    words = len(s.split())
    if not 50 <= words <= 90:
        err(f"{p}: summary has {words} words (must be 50 to 90)")
    if not 3 <= sentences(s) <= 4:
        err(f"{p}: summary has {sentences(s)} sentences (must be 3 or 4)")
    if it.get("action") is not None and (not isinstance(it["action"], str) or len(it["action"]) > 200):
        err(f"{p}: action must be null or text up to 200 characters")
    if it.get("source") not in source_ids:
        err(f"{p}: source '{it.get('source')}' is not in data/sources.json")
    url = str(it.get("url", ""))
    if not url.startswith("https://") or " " in url:
        err(f"{p}: url must be a full https:// link")
    for k in ("published", "added", "checked"):
        v = it.get(k)
        if not isinstance(v, str) or not DATE.match(v):
            err(f"{p}: '{k}' must be YYYY-MM-DD")
            continue
        try:
            if date(v) > today:
                err(f"{p}: '{k}' is in the future")
        except ValueError:
            err(f"{p}: '{k}' is not a real date")
    for k in ("eventDate", "deadline"):
        v = it.get(k)
        if v is not None and (not isinstance(v, str) or not DATE.match(v)):
            err(f"{p}: '{k}' must be YYYY-MM-DD or null")
    if it.get("category") not in CATEGORIES:
        err(f"{p}: category must be one of {CATEGORIES}")
    cats = it.get("categories")
    if not isinstance(cats, list) or not cats or any(c not in CATEGORIES for c in cats):
        err(f"{p}: categories must be a non-empty list of {CATEGORIES}")
    elif it.get("category") != cats[0]:
        err(f"{p}: categories must start with the primary category")
    elif len(set(cats)) != len(cats):
        err(f"{p}: categories repeat")
    if it.get("geo") not in GEO:
        err(f"{p}: geo must be one of {sorted(GEO)}")
    aud = it.get("audience")
    if not isinstance(aud, list) or any(a not in AUDIENCE for a in aud):
        err(f"{p}: audience must be a list of {sorted(AUDIENCE)}")
    if it.get("status") not in STATUS:
        err(f"{p}: status must be one of {sorted(STATUS)}")
    if it.get("status") == "corrected" and not it.get("correction"):
        err(f"{p}: a corrected item needs a correction note")
    if it.get("method") not in METHOD:
        err(f"{p}: method must be one of {sorted(METHOD)}")
    r = it.get("radar")
    if r is not None and not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", str(r)):
        err(f"{p}: radar must be a Radar listing id or null")
    also = it.get("also")
    if not isinstance(also, list) or any(not isinstance(a, dict) or not str(a.get("url", "")).startswith("https://") or not a.get("publisher") for a in also):
        err(f"{p}: also must be a list of {{publisher, url}} with https links")


def main():
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).date()

    sources = load(os.path.join(DATA, "sources.json"))
    source_ids = set()
    if sources:
        for s in sources.get("sources", []):
            for k in ("id", "name", "url", "type", "tier", "method", "geo", "categories", "status"):
                if k not in s:
                    err(f"sources.json {s.get('id', '?')}: missing '{k}'")
            if s.get("method") == "rss" and not str(s.get("feed", "")).startswith("https://"):
                err(f"sources.json {s.get('id')}: rss source needs an https feed")
            if s.get("id") in source_ids:
                err(f"sources.json: duplicate id {s.get('id')}")
            source_ids.add(s.get("id"))

    # Archive: every item ever published, by the month it was added.
    archive, months = {}, {}
    for path in sorted(glob.glob(os.path.join(DATA, "archive", "????-??.json"))):
        month = os.path.basename(path)[:7]
        doc = load(path)
        if not doc:
            continue
        if doc.get("month") != month:
            err(f"archive/{month}.json: 'month' must be {month}")
        items = doc.get("items", [])
        months[month] = len(items)
        for it in items:
            check_item(it, f"archive/{month}", source_ids, today)
            if str(it.get("added", ""))[:7] != month:
                err(f"archive/{month} {it.get('id')}: belongs in archive/{str(it.get('added', ''))[:7]}.json")
            if it.get("id") in archive:
                err(f"archive: id {it.get('id')} appears more than once")
            archive[it.get("id")] = it
    index = load(os.path.join(DATA, "archive", "index.json"))
    if index is not None:
        listed = {m.get("month"): m.get("count") for m in index.get("months", [])}
        if listed != months:
            err(f"archive/index.json must list every month file with its item count: expected {months}")
        order = [m.get("month") for m in index.get("months", [])]
        if order != sorted(order, reverse=True):
            err("archive/index.json: list months newest first")

    latest = load(os.path.join(DATA, "latest.json"))
    if latest:
        if latest.get("schema") != 1:
            err("latest.json: schema must be 1")
        for k in ("updated", "nextDue"):
            if not STAMP.match(str(latest.get(k, ""))):
                err(f"latest.json: '{k}' must be like 2026-12-09T07:19:00+02:00")
        items = latest.get("items")
        if not isinstance(items, list) or not items:
            err("latest.json: items must be a non-empty list (never publish an empty feed)")
            items = []
        if len(items) > MAX_ITEMS:
            err(f"latest.json: more than {MAX_ITEMS} items")
        try:
            ref = date(str(latest.get("updated", ""))[:10])
        except ValueError:
            ref = today
        seen_ids, seen_urls = set(), set()
        for it in items:
            check_item(it, "latest", source_ids, today)
            if it.get("id") in seen_ids:
                err(f"latest: duplicate id {it.get('id')}")
            if it.get("url") in seen_urls:
                err(f"latest: duplicate url {it.get('url')}")
            seen_ids.add(it.get("id"))
            seen_urls.add(it.get("url"))
            if it.get("status") not in SHOWN:
                err(f"latest {it.get('id')}: only active or corrected items belong in latest.json")
            if archive.get(it.get("id")) != it:
                err(f"latest {it.get('id')}: must be identical to its record in archive/{str(it.get('added', ''))[:7]}.json")
            try:
                age = (ref - date(it["published"])).days
                open_deadline = it.get("deadline") and date(it["deadline"]) >= ref
                exempt = it.get("category") in ("bursaries", "funding") and open_deadline
                if age > HARD_AGE_DAYS and not exempt:
                    err(f"latest {it.get('id')}: published {age} days before 'updated'; archive it")
                elif age > MAX_AGE_DAYS and not exempt:
                    warnings.append(f"latest {it.get('id')}: older than {MAX_AGE_DAYS} days; archive it unless the feed would run short")
            except (KeyError, ValueError, TypeError):
                pass
        dates = [it.get("published", "") for it in items]
        if dates != sorted(dates, reverse=True):
            err("latest.json: list items newest first by 'published'")
        shown = {c for it in items for c in it.get("categories", [])}
        if len(shown) < 2:
            warnings.append("latest.json: fewer than two categories have news")

    runs = load(os.path.join(DATA, "runs.json"))
    if runs is not None and not isinstance(runs.get("runs"), list):
        err("runs.json: must hold a 'runs' list")

    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("ERROR:", e)
    if errors:
        print(f"\n{len(errors)} error(s). Do not push.")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

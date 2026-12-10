"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}

TRACKING_PARAMS = {"fbclid", "gclid", "mc_cid", "mc_eid", "ref"}


def load(path="data/jobs.json"):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize_city(city):
    c = city.strip()
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience", ""))
    return y is not None and y <= 1


def _canonical_url(url):
    """Normalize a URL for duplicate comparison by stripping tracking params."""
    if not url:
        return ""
    parts = urlsplit(url.strip())
    kept_query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)
    ]
    kept_query.sort()
    path = parts.path.rstrip("/") or "/" if (parts.scheme and parts.netloc) else parts.path
    return urlunsplit((
        parts.scheme.lower(),
        parts.netloc.lower(),
        path,
        urlencode(kept_query, doseq=True),
        "",
    ))


def dedupe(jobs):
    """Remove duplicate posts (same company + title + city, or same base URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        key = (
            j["company"].strip().lower(),
            j["title"].strip().lower(),
            normalize_city(j["city"]).lower(),
        )
        canon_url = _canonical_url(j.get("url", ""))
        if key in seen_keys or (canon_url and canon_url in seen_urls):
            continue
        seen_keys.add(key)
        if canon_url:
            seen_urls.add(canon_url)
        out.append(j)
    return out


def fresher_feed(jobs):
    freshers = [j for j in jobs if is_fresher(j)]
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(freshers)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter, normalize, dedupe, and return jobs sorted newest first."""
    if fresher_only:
        results = fresher_feed(jobs)
    else:
        results = [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)]

    if city is not None and city.strip():
        target_city = normalize_city(city)
        results = [j for j in results if j["city"] == target_city]

    if role_contains is not None and role_contains.strip():
        needle = role_contains.strip().lower()
        results = [
            j
            for j in results
            if needle in j.get("title", "").lower()
            or needle in j.get("company", "").lower()
        ]

    return sorted(results, key=lambda j: j.get("posted_on") or "", reverse=True)

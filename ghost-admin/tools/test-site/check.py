#!/usr/bin/env python3
"""Automated launch checks against the local test site. Exits 1 on any failure."""
import argparse, re, sys
from api import Ghost

SERIES = ["operational-learning", "data-done-right", "across-the-divide",
          "real-talk-to-real-results", "architecture-that-persuades", "who-pays-for-clarity"]
RETIRED = [r"Real Talk\. Real Strategy", r"Down to the Hardware", "#" + "4A8A7A"]

a = argparse.ArgumentParser(); a.add_argument("--port", default="2368"); a = a.parse_args()
g = Ghost(a.port); g.login()
bad = []


def check(ok, label):
    print(("PASS  " if ok else "FAIL  ") + label)
    if not ok:
        bad.append(label)


def items(kind):
    out, page = [], 1
    while page:
        r = g.call("GET", f"{kind}/?limit=100&page={page}&filter=status:published&fields=slug,title,visibility")
        out += r[kind]; page = r["meta"]["pagination"]["next"]
    return out


_, _, home = g.get("/")
cards = re.findall(r'class="bwf-series-card"[^>]*href="([^"]+)"', home)
check(cards == [f"/{s}/" for s in SERIES], f"home shows the six series cards once, in order ({len(cards)} found)")
check(len(re.findall(r'<section class="bwf-series-nav\b', home)) == 1 and "sn.className" not in home, "old injected series row is absent")
check("Grounded certainty for digital transformation leaders." in home, "tagline is on the home page")
check(re.search(r'<p class="bwf-role-line">[^<]+</p>', home), "role line is under the headline")
check('property="og:image"' in home, "home page has a sharing image")

for s in SERIES:
    code, where, html = g.get(f"/{s}/")
    n = len(re.findall(r'<article class="gh-card\b', html))
    check(code == 200 and "<h1" in html and n > 0, f"/{s}/ opens with a heading and {n} articles")
check(g.get(f"/tag/{SERIES[1]}/")[1] == f"/{SERIES[1]}/", "old tag address redirects to the series page")

pages = [(k, i) for k in ("posts", "pages") for i in items(k)]
broken, moved, retired, bare = [], [], [], []
for kind, i in pages:
    code, where, html = g.get(f"/{i['slug']}/")
    if code != 200: broken.append(i["slug"]); continue
    if where != f"/{i['slug']}/": moved.append(f"{i['slug']} -> {where}")
    if any(re.search(p, html, re.I) for p in RETIRED): retired.append(i["slug"])
    if kind == "posts" and 'property="og:image"' not in html: bare.append(i["slug"])
check(not broken, f"all {len(pages)} published posts and pages open {broken or ''}")
check(not moved, f"every address is unchanged {moved or ''}")
check(not any(re.search(p, home, re.I) for p in RETIRED), "no retired brand language on the home page")
for label, L in (("contain retired brand language (review the text)", retired), ("have no sharing image", bare)):
    if L: print(f"NOTE  {len(L)} items {label}: {', '.join(L)}")
print(f"\n{len(bad)} failed." if bad else "\nAll checks passed.")
sys.exit(bool(bad))

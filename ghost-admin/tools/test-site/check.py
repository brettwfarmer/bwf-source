#!/usr/bin/env python3
"""Automated launch checks against the local test site. Exits 1 on any failure."""
import argparse, re, sys
from api import Ghost

SERIES = ["operational-learning", "data-done-right", "across-the-divide",
          "real-talk-to-real-results", "architecture-that-persuades", "who-pays-for-clarity",
          "decision-system", "what-the-owner-owns"]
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
check(cards == [f"/{s}/" for s in SERIES], f"home shows the {len(SERIES)} series cards once, in order ({len(cards)} found)")
check(len(re.findall(r'<section class="bwf-series-nav\b', home)) == 1 and "sn.className" not in home, "old injected series row is absent")
check("Grounded certainty for digital transformation leaders." in home, "tagline is on the home page")
check(re.search(r'<p class="bwf-role-line">[^<]+</p>', home), "role line is under the headline")
check('property="og:image"' in home, "home page has a sharing image")

for s in SERIES:
    code, where, html = g.get(f"/{s}/")
    n = len(re.findall(r'<article class="gh-card\b', html))
    check(code == 200 and "<h1" in html and n > 0, f"/{s}/ opens with a heading and {n} articles")
stuck = [s for s in SERIES if g.get(f"/tag/{s}/")[1] != f"/{s}/"]
check(not stuck, f"old tag addresses redirect to the series pages {stuck or ''}")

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

have = {i["slug"] for k, i in pages if k == "pages"}
for path in ["/"] + [f"/{s}/" for s in ("about", "contact", "resources", "privacy") if s in have]:
    html = g.get(path)[2]
    check(re.search(r'<meta name="description" content="[^"]+', html) and re.search(r'property="og:image" content="[^"]*bwf-share', html),
          f"{path} has a search description and the current link preview picture")
menu = re.findall(r'<li class="nav-[^"]*"[^>]*>\s*<a href="([^"]+)"', home)
check(any("/start-here-" in u for u in menu) and not any("/resources/" in u for u in menu),
      "the menu has Start here and not Resources")

# "Read more" is scoped to the post's own series by the filter in post.hbs. Stock
# Source filters on id alone, which ended every article with the same four recent
# posts. Two earlier attempts at that filter left the block missing from the whole
# site while every check here still passed, so it is checked explicitly now.
tagged = g.call("GET", "posts/?limit=100&filter=status:published&fields=slug&include=tags")["posts"]
lead = [p["tags"][0]["slug"] for p in tagged if p.get("tags")]
# A series with one article has nothing more to read, so test one with several.
sample = next((p for p in tagged
               if p.get("tags") and p["tags"][0]["slug"] in SERIES
               and lead.count(p["tags"][0]["slug"]) > 1), None)
if sample is None:
    check(False, "found a published post in a series to test Read more against")
else:
    slug, tag = sample["slug"], sample["tags"][0]["slug"]
    body = g.get(f"/{slug}/")[2]
    check(re.search(r'<a class="gh-article-tag" href="[^"]+">[^<]+</a>', body),
          f"the series name shows above the title on /{slug}/")
    tail = body[body.find("Read more"):]
    related = re.findall(r'class="gh-card-title[^"]*"[^>]*>\s*<a href="[^"]*?/([^/"]+)/"', tail)
    if not related:
        related = re.findall(r'<a class="gh-card-title[^"]*" href="[^"]*?/([^/"]+)/"', tail)
    in_tag = {i["slug"] for i in g.call(
        "GET", f"posts/?limit=all&filter=status:published%2Btag:{tag}&fields=slug")["posts"]}
    stray = [r for r in related if r not in in_tag]
    check(bool(related) and not stray,
          f"Read more on /{slug}/ stays inside {tag} ({len(related)} shown{', stray: ' + ', '.join(stray) if stray else ''})")
for label, L in (("contain retired brand language (review the text)", retired), ("have no sharing image", bare)):
    if L: print(f"NOTE  {len(L)} items {label}: {', '.join(L)}")
print(f"\n{len(bad)} failed." if bad else "\nAll checks passed.")
sys.exit(bool(bad))

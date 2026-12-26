#!/usr/bin/env python3
"""Load the approved website copy into the LOCAL test site, then read it back.

The copy is in approved-copy.json: series page descriptions, tags for untagged
posts, subheads, the author bio, and the About and Contact pages. Article text,
titles, and addresses are never touched. A tag that does not exist is reported,
not created, because creating one is Brett's decision. Exits 1 if anything that
was written does not read back the same.
"""
import argparse, json, pathlib, re
from api import Ghost

a = argparse.ArgumentParser(); a.add_argument("--port", default="2368"); a = a.parse_args()
g = Ghost(a.port); g.login()
copy = json.loads(pathlib.Path(__file__).with_name("approved-copy.json").read_text(encoding="utf-8"))
done, skipped, wrong = 0, [], []


def everything(kind, extra=""):
    out, page = {}, 1
    while page:
        r = g.call("GET", f"{kind}/?limit=100&page={page}{extra}")
        out.update({i["slug"]: i for i in r[kind]})
        page = r["meta"]["pagination"]["next"]
    return out


def save(kind, item, fields, query=""):
    global done
    body = dict(fields)
    if kind in ("posts", "pages"):
        body["updated_at"] = item["updated_at"]        # Ghost refuses a stale write
    g.call("PUT", f"{kind}/{item['id']}/{query}", {kind: [body]})
    done += 1


tags = everything("tags")
for slug, text in copy["tag_descriptions"].items():
    if slug in tags:
        save("tags", tags[slug], {"name": tags[slug]["name"], "description": text})
    else:
        skipped.append(f"description for missing tag {slug}")

posts, by_name = everything("posts", "&include=tags"), {t["name"]: t for t in tags.values()}
changes = {slug: {"custom_excerpt": text} for slug, text in copy["subheads"].items()}
for slug, (old, new) in copy["subhead_fixes"].items():
    now = (posts.get(slug) or {}).get("custom_excerpt") or ""
    if old in now:
        changes.setdefault(slug, {})["custom_excerpt"] = now.replace(old, new)
    elif new not in now:
        skipped.append(f"subhead fix for {slug}: expected wording not found")
for slug, name in copy["post_tags"].items():
    if name not in by_name:
        skipped.append(f'{slug}: no tag named "{name}"')
        continue
    has = [{"id": t["id"]} for t in (posts.get(slug) or {}).get("tags", [])]
    want = {"id": by_name[name]["id"]}
    if want not in has:                                # first tag is the primary tag
        changes.setdefault(slug, {})["tags"] = [want] + has
for slug, fields in changes.items():
    if slug in posts:
        save("posts", posts[slug], fields)
    else:
        skipped.append(f"missing post {slug}")

pages = everything("pages")
for slug, fields in copy["pages"].items():
    if slug in pages:
        save("pages", pages[slug], fields, "?source=html")
    else:
        skipped.append(f"missing page {slug}")

users = everything("users")
for slug, bio in copy["author_bio"].items():
    if slug in users:
        u = users[slug]
        save("users", u, {"name": u["name"], "email": u["email"], "bio": bio})
    else:
        skipped.append(f"missing author {slug}")

# Read everything back from Ghost rather than trusting the writes.
tags, after, users = everything("tags"), everything("posts", "&include=tags"), everything("users")
for slug, text in copy["tag_descriptions"].items():
    if slug in tags and tags[slug]["description"] != text: wrong.append(slug)
for slug, fields in changes.items():
    if slug not in after: continue
    p, before = after[slug], posts[slug]
    if "custom_excerpt" in fields and p["custom_excerpt"] != fields["custom_excerpt"]: wrong.append(slug)
    if "tags" in fields and p["tags"][0]["id"] != fields["tags"][0]["id"]: wrong.append(slug)
    if any(p[k] != before[k] for k in ("title", "slug", "lexical", "published_at", "status")):
        wrong.append(f"{slug} (article itself changed)")
for slug, bio in copy["author_bio"].items():
    if slug in users and users[slug]["bio"] != bio: wrong.append(slug)
plain = lambda h: re.sub(r"\W+", "", re.sub(r"<[^>]+>|&\w+;|&#\w+;|['’]", "", h))
for slug, fields in copy["pages"].items():
    if slug in pages:
        shown = plain(g.get(f"/{slug}/")[2])
        if not all(plain(p) in shown for p in re.findall(r"<(?:p|li|h2)>.*?</(?:p|li|h2)>", fields["html"])):
            wrong.append(f"/{slug}/")

print(("FAIL  " if wrong else "PASS  ") + f"approved copy: {done} items loaded and read back {wrong or ''}")
if skipped:
    print(f"NOTE  {len(skipped)} copy items skipped: " + "; ".join(skipped))
raise SystemExit(bool(wrong))

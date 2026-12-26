"""Work out, write, and verify the approved website copy. Shared by the local
test site (apply_copy.py) and the one-time live load (../load_live_copy.py), so
what Brett reviews and what goes live come from the same code.

`g` is any client with call(method, path, data) for the Ghost Admin API.
Article text, titles, addresses, dates, and status are never sent.
"""
import json, pathlib, re

COPY = pathlib.Path(__file__).with_name("approved-copy.json")
ARTICLE = ("title", "slug", "lexical", "published_at", "status")


def load():
    return json.loads(COPY.read_text(encoding="utf-8"))


def everything(g, kind, extra=""):
    out, page = {}, 1
    while page:
        r = g.call("GET", f"{kind}/?limit=100&page={page}{extra}")
        out.update({i["slug"]: i for i in r[kind]})
        page = r["meta"]["pagination"]["next"]
    return out


def read(g):
    return {"tags": everything(g, "tags"), "posts": everything(g, "posts", "&include=tags"),
            "pages": everything(g, "pages", "&formats=html,lexical"), "users": everything(g, "users")}


def words(html):
    """Letters and digits only, so markup and quote styles do not count as changes."""
    return re.sub(r"\W+", "", re.sub(r"<[^>]+>|&#?\w+;|['’]", "", html or ""))


def links(html):
    return [re.sub(r"^https?://[^/]*brettwfarmer\.com(?=/)|^http://localhost:\d+|^__GHOST_URL__", "", u)
            for u in re.findall(r'href="([^"]+)"', html or "")] + \
           [u.rsplit("/", 1)[-1] for u in re.findall(r'<img[^>]* src="([^"]+)"', html or "")]


def plan(copy, now):
    """Return (changes, skipped). Each change is one record with only the fields
    that differ, so running twice changes nothing the second time."""
    changes, skipped = [], []

    def want(kind, slug, fields):
        item = now[kind].get(slug)
        if item is None:
            skipped.append(f"no {kind[:-1]} at {slug}")
            return
        diff = {k: v for k, v in fields.items() if item.get(k) != v}
        if "html" in diff and words(item["html"]) == words(diff["html"]) and links(item["html"]) == links(diff["html"]):
            del diff["html"]
        if diff:
            before = {("lexical" if k == "html" else k): item.get("lexical" if k == "html" else k) for k in diff}
            changes.append({"kind": kind, "slug": slug, "id": item["id"], "fields": diff, "before": before})

    names = {t["name"] for t in now["tags"].values()}
    for name, slug in copy["new_tags"].items():
        if name not in names:
            changes.append({"kind": "tags", "slug": slug, "id": None, "fields": {"name": name, "slug": slug}, "before": None})
            names.add(name)
    for slug, text in copy["tag_descriptions"].items():
        want("tags", slug, {"description": text})

    posts = {slug: {"custom_excerpt": text} for slug, text in copy["subheads"].items()}
    for slug, (old, new) in copy["subhead_fixes"].items():
        have = (now["posts"].get(slug) or {}).get("custom_excerpt") or ""
        if old in have:
            posts.setdefault(slug, {})["custom_excerpt"] = have.replace(old, new)
        elif new not in have:
            skipped.append(f"subhead fix for {slug}: expected wording not found")
    for slug, name in copy["post_tags"].items():
        have = [t["name"] for t in (now["posts"].get(slug) or {}).get("tags", [])]
        if name not in names:
            skipped.append(f'{slug}: no tag named "{name}"')
        elif name not in have:                         # first tag is the primary tag
            posts.setdefault(slug, {})["tags"] = [name] + have
    for slug, fields in posts.items():
        item = now["posts"].get(slug)
        if item:                                       # compare tags by name
            now["posts"][slug] = {**item, "tags": [t["name"] if isinstance(t, dict) else t for t in item["tags"]]}
        want("posts", slug, fields)
    for slug, fields in copy["pages"].items():
        want("pages", slug, fields)
    for slug, fields in copy.get("new_pages", {}).items():
        if slug in now["pages"]:
            want("pages", slug, fields)
        else:
            changes.append({"kind": "pages", "slug": slug, "id": None, "before": None,
                            "fields": {**fields, "slug": slug, "status": "published"}})
    for slug, bio in copy["author_bio"].items():
        want("users", slug, {"bio": bio})
    return changes, skipped


def write(g, change, fields=None):
    """Write one record. Ghost refuses the write if someone edited it meanwhile."""
    kind, body = change["kind"], dict(fields or change["fields"])
    if change["id"] is None:
        g.call("POST", f"{kind}/" + ("?source=html" if "html" in body else ""), {kind: [body]})
        return
    now = g.call("GET", f"{kind}/{change['id']}/")[kind][0]
    if "tags" in body:
        body["tags"] = [{"name": n} for n in body["tags"]]
    if kind in ("posts", "pages"):
        body["updated_at"] = now["updated_at"]
    elif kind == "tags":
        body["name"] = now["name"]
    else:
        body.update(name=now["name"], email=now["email"])
    g.call("PUT", f"{kind}/{change['id']}/" + ("?source=html" if "html" in body else ""), {kind: [body]})


def verify(copy, before, after):
    """Return what is still wrong after writing, read back from Ghost."""
    left, _ = plan(copy, after)
    wrong = [f"{c['kind']}/{c['slug']}: {', '.join(c['fields'])}" for c in left]
    for slug, p in before["posts"].items():
        if any(after["posts"].get(slug, {}).get(k) != p[k] for k in ARTICLE):
            wrong.append(f"{slug}: the article itself changed")
    return wrong

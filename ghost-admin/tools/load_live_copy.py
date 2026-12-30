#!/usr/bin/env python3
"""Put the pre-launch text back on the LIVE site. Run by Brett.

The load itself was done once, at the 2026-12-29 launch, and is now turned off:
running it again would overwrite newer edits made in Ghost Admin.

    ./load_live_copy.py --restore FILE      # puts the saved old text back

WRITES TO THE LIVE SITE, as a one-time exception Brett approved on 2026-12-25.
Restoring also replaces any edits made to those fields since the launch.

- Asks for the Admin API URL and key each time. The key is never shown, saved,
  or accepted as an argument. Delete the Ghost integration afterward.
- Saves the old text to ~/bwf-copy-backup before writing. That folder is outside
  this repository; never commit it.
- Shows old and new text for every change and writes only if APPLY is typed.
- Creates the two approved tags and the Privacy page, and never touches article text, titles, or
  addresses. Reads everything back at the end. Safe to run again.
"""
import argparse, base64, getpass, hashlib, hmac, json, os, pathlib, re, sys, time
import urllib.error, urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "test-site"))
import copy_core as core

DEFAULT = "https://brettwfarmer.ghost.io"
AGENT = {"User-Agent": "bwf-copy-loader", "Accept-Version": "v6.0"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, url):
        raise SystemExit(f"That address redirects to {url.split('/ghost/')[0]}. Run again with that API URL.")


class Live:
    def __init__(self, base, key):
        self.base, (self.kid, self.secret) = base, key.split(":")
        self.op = urllib.request.build_opener(NoRedirect())

    def token(self):
        b = lambda d: base64.urlsafe_b64encode(d).rstrip(b"=")
        now = int(time.time())
        s = b(json.dumps({"alg": "HS256", "typ": "JWT", "kid": self.kid}).encode()) + b"." + \
            b(json.dumps({"iat": now, "exp": now + 240, "aud": "/admin/"}).encode())
        return (s + b"." + b(hmac.new(bytes.fromhex(self.secret), s, hashlib.sha256).digest())).decode()

    def call(self, method, path, data=None):
        req = urllib.request.Request(f"{self.base}/ghost/api/admin/{path}", method=method,
            data=None if data is None else json.dumps(data).encode(),
            headers={**AGENT, "Authorization": f"Ghost {self.token()}", "Content-Type": "application/json"})
        try:
            text = self.op.open(req, timeout=60).read()
        except urllib.error.HTTPError as e:
            raise SystemExit(f"Ghost refused {method} {path.split('?')[0]} ({e.code}): "
                             f"{e.read()[:300].decode(errors='replace')}\nNothing after this point was written.")
        return json.loads(text) if text else None


def show(c, fields, before):
    print(f"\n{c['kind'][:-1].upper()}  {c['slug']}" + ("   (new)" if c["id"] is None else ""))
    for k, v in fields.items():
        if k == "html" or k == "lexical":
            print("  page text: the approved text" if k == "html" else "  page text: old text put back")
            continue
        print(f"  {k}\n    old: {(before or {}).get(k) or '(empty)'}\n    new: {v or '(empty)'}")


a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--restore", metavar="FILE"); a = a.parse_args()
if not a.restore:
    raise SystemExit("The launch copy was loaded on 2026-12-29. Loading it again would overwrite newer edits. "
                     "Edit wording in Ghost Admin. To put the old text back, use --restore FILE.")

base = (input(f"Admin API URL [{DEFAULT}]: ").strip() or DEFAULT).rstrip("/")
if not re.match(r"https://[^/]+$|http://localhost:\d+$", base):
    raise SystemExit("Use the API URL from the Ghost integration, starting with https://")
key = getpass.getpass("Admin API key (hidden as you paste): ").strip()
if not re.fullmatch(r"[0-9a-f]+:[0-9a-f]+", key):
    raise SystemExit("That is not an Admin API key. It has two parts joined by a colon.")
g = Live(base, key)
site = g.call("GET", "site/")["site"]
print(f"Connected to {site['title']} at {site['url']}")

now = core.read(g)
if a.restore:
    saved = json.loads(pathlib.Path(a.restore).read_text(encoding="utf-8"))
    if saved["site"] != site["url"]:
        raise SystemExit(f"That backup is from {saved['site']}.")
    changes = [c for c in saved["changes"] if c["id"]]
    skipped = [f"{c['kind'][:-1]} {c['slug']} was created by the load; delete it in Ghost Admin if you want it gone"
               for c in saved["changes"] if not c["id"]]
    todo = [(c, c["before"]) for c in changes]
    for c, f in todo:
        show(c, f, c["fields"])
else:
    try:
        urllib.request.urlopen(urllib.request.Request(site["url"].rstrip("/") + "/decision-system/", headers=AGENT), timeout=30)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"/decision-system/ does not open yet ({e.code}). Upload the theme and routes.yaml first.")
    changes, skipped = core.plan(core.load(), now)
    # An integration key may not edit staff profiles, so the bio is pasted by hand.
    if any(c["kind"] == "users" for c in changes):
        skipped.append("author bio: paste it by hand in Settings > Staff")
    changes = [c for c in changes if c["kind"] != "users"]
    todo = [(c, c["fields"]) for c in changes]
    for c, f in todo:
        show(c, f, c["before"])

for s in skipped:
    print(f"\nSKIPPED  {s}")
if not todo:
    raise SystemExit("\nNothing to change.")
if input(f"\n{len(todo)} changes to {site['url']}. Type APPLY to write them: ").strip() != "APPLY":
    raise SystemExit("Nothing was written.")

if not a.restore:
    folder = pathlib.Path.home() / "bwf-copy-backup"
    folder.mkdir(mode=0o700, exist_ok=True)
    backup = folder / time.strftime("before-%Y%m%d-%H%M%S.json")
    with os.fdopen(os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f:
        json.dump({"site": site["url"], "changes": changes}, f, ensure_ascii=False, indent=1)
    print(f"Old text saved to {backup}\nTo undo: {sys.argv[0]} --restore {backup}")

for n, (c, fields) in enumerate(todo, 1):
    core.write(g, c, fields)
    print(f"  {n}/{len(todo)}  {c['kind'][:-1]} {c['slug']}")

after = core.read(g)
if a.restore:
    names = lambda v: [t["name"] for t in v] if isinstance(v, list) and v and isinstance(v[0], dict) else v
    wrong = [c["slug"] for c in changes for k, v in c["before"].items()
             if (names(after[c["kind"]][c["slug"]].get(k)) or None) != (v or None)]
else:
    wrong = [w for w in core.verify(core.load(), now, after) if not w.startswith("users/")]
print(("\nFAIL  did not read back correctly: " + "; ".join(wrong)) if wrong
      else f"\nPASS  all {len(todo)} changes read back correctly.")
print("Now delete the integration in Ghost Admin so the key stops working.")
raise SystemExit(bool(wrong))

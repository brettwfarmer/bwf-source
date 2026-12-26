#!/usr/bin/env python3
"""Load content, theme, routes, styles, and settings into the local test site.
Applies the same things launch applies by hand in Ghost Admin."""
import argparse, json, pathlib, re
from api import Ghost, EMAIL, PASSWORD

ADMIN = pathlib.Path(__file__).resolve().parents[2]
LIVE = "https://www.brettwfarmer.com"
THEME = {
    "site_background_color": "#040A1C", "header_style": "Landing", "background_image": False,
    "signup_heading": "New articles by email",
    "signup_subheading": "On leading technology change, from the first plan to everyday use.",
}
MENU = [("Home", "/"), ("About", "/about/"),
        ("Start here", "/start-here-if-you-inherited-a-function-you-didnt-build/"), ("Let's Connect!", "/contact/")]
FOOTER = [("Privacy", "/privacy/"), ("Sign up", "#/portal/")]
SEARCH = "Articles on leading technology and transformation, from the first plan to everyday use. By Brett W. Farmer."
nav = lambda items: json.dumps([{"label": l, "url": u} for l, u in items])
TAGLINE = "Grounded certainty for digital transformation leaders."

a = argparse.ArgumentParser()
a.add_argument("--port", default="2368"); a.add_argument("--zip", required=True); a.add_argument("--export")
a = a.parse_args()
g = Ghost(a.port)

g.call("POST", "authentication/setup/", {"setup": [{
    "name": "Local preview", "email": EMAIL, "password": PASSWORD, "blogTitle": "Brett W. Farmer"}]})
g.login()
for kind in ("posts", "pages"):                        # Ghost's own starter content
    for p in g.call("GET", f"{kind}/?limit=100&fields=id")[kind]:
        g.call("DELETE", f"{kind}/{p['id']}/")

if a.export:
    text = pathlib.Path(a.export).read_text(encoding="utf-8")
    # Exports store the site's own address as a placeholder. Images are not in
    # the export, so point them at the live site; leave page links local.
    text = text.replace("__GHOST_URL__/content/", f"{LIVE}/content/")
    g.upload("db/", "importfile", "export.json", text.encode(), "application/json")
    print("Content imported.")

name = g.upload("themes/upload/", "file", pathlib.Path(a.zip).name,
                pathlib.Path(a.zip).read_bytes(), "application/zip")["themes"][0]["name"]
g.call("PUT", f"themes/{name}/activate/")
g.upload("settings/routes/yaml/", "routes", "routes.yaml", (ADMIN / "routes.yaml").read_bytes(), "application/x-yaml")
# The reference copy carries working notes. Page source is public, so what gets
# applied (here and at launch) is the same file with every comment removed.
styles = re.sub(r"<!--.*?-->|/\*.*?\*/", "", (ADMIN / "code-injection-head-3.0.html").read_text(), flags=re.S)
styles = re.sub(r"\n\s*\n+", "\n", styles).strip() + "\n"
pathlib.Path(a.zip).with_name("site-header-styles.html").write_text(styles)
img = {k: g.upload("images/upload/", "file", f, (ADMIN / "brand" / f).read_bytes(), "image/png")["images"][0]["url"]
       for k, f in (("logo", "bwf-logo-on-navy-1600.png"), ("icon", "bwf-icon-navy-512.png"),
                    ("share", "bwf-share-1200x630.png"))}
g.call("PUT", "settings/", {"settings": [
    {"key": "logo", "value": img["logo"]}, {"key": "icon", "value": img["icon"]},
    {"key": "accent_color", "value": "#7EB3CC"}, {"key": "description", "value": TAGLINE},
    {"key": "og_image", "value": img["share"]}, {"key": "twitter_image", "value": img["share"]},
    {"key": "meta_description", "value": SEARCH},
    {"key": "navigation", "value": nav(MENU)}, {"key": "secondary_navigation", "value": nav(FOOTER)},
    {"key": "codeinjection_head", "value": styles},
    {"key": "codeinjection_foot", "value": ""}]})
cs = g.call("GET", "custom_theme_settings/")["custom_theme_settings"]
for c in cs:
    c["value"] = THEME.get(c["key"], c["value"])
g.call("PUT", "custom_theme_settings/", {"custom_theme_settings": cs})
print(f"Theme {name}, routes, styles, logo, and settings applied.")

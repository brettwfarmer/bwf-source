"""Minimal client for the LOCAL test Ghost only. The host is fixed to localhost
on purpose, so nothing here can reach the live site. Standard library only."""
import http.cookiejar, json, urllib.error, urllib.request, uuid

EMAIL, PASSWORD = "preview@example.com", "Local-preview-only-7731!"


class Ghost:
    def __init__(self, port):
        self.site = f"http://localhost:{port}"
        self.op = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, data=None, raw=None, ctype="application/json"):
        body = raw if raw is not None else (json.dumps(data).encode() if data is not None else None)
        req = urllib.request.Request(f"{self.site}/ghost/api/admin/{path}", body, method=method, headers={
            "Content-Type": ctype, "Origin": self.site, "Accept-Version": "v6.0"})
        try:
            text = self.op.open(req, timeout=300).read()
        except urllib.error.HTTPError as e:
            raise SystemExit(f"{method} {path} failed: {e.code} {e.read()[:600].decode(errors='replace')}")
        return json.loads(text) if text[:1] in (b"{", b"[") else text

    def upload(self, path, field, name, data, ctype):
        b = uuid.uuid4().hex
        head = (f'--{b}\r\nContent-Disposition: form-data; name="{field}"; filename="{name}"\r\n'
                f'Content-Type: {ctype}\r\n\r\n').encode()
        return self.call("POST", path, raw=head + data + f"\r\n--{b}--\r\n".encode(),
                         ctype=f"multipart/form-data; boundary={b}")

    def login(self):
        self.call("POST", "session/", {"username": EMAIL, "password": PASSWORD})

    def get(self, path):
        """Return (status, final path, html) for a public page."""
        try:
            r = self.op.open(self.site + path, timeout=60)
            return r.status, r.geturl()[len(self.site):], r.read().decode(errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, path, ""

"""Vercel entry point. vercel.json rewrites every request to /api/index?__p=<original path>;
this restores the original path before Flask routes it."""
import os
import sys
from urllib.parse import parse_qsl, urlencode

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root, for `clinic`

from clinic import create_app  # noqa: E402

app = create_app()


class RestorePath:
    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, environ, start_response):
        seen = f'{environ.get("PATH_INFO", "")}?{environ.get("QUERY_STRING", "")}'
        if environ.get("PATH_INFO", "").startswith("/api/index"):
            pairs = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
            # Vercel can apply the rewrite again to /api/index itself, adding __p=api/index: skip that one.
            paths = [v.strip("/") for k, v in pairs if k == "__p"]
            real = [v for v in paths if not v.startswith("api/index")]
            environ["PATH_INFO"] = "/" + (real[0] if real else "")
            environ["QUERY_STRING"] = urlencode([(k, v) for k, v in pairs if k != "__p"])

        def start(status, headers, exc_info=None):         # shows what Vercel passed in, for debugging
            return start_response(status, headers + [("X-Shifa-Path", seen[:300].encode("ascii", "replace").decode())], exc_info)
        return self.wsgi(environ, start)


app.wsgi_app = RestorePath(app.wsgi_app)

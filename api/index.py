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
        if environ.get("PATH_INFO", "").startswith("/api/index"):
            pairs = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
            original = next((v for k, v in pairs if k == "__p"), "")
            environ["PATH_INFO"] = "/" + original.lstrip("/")
            environ["QUERY_STRING"] = urlencode([(k, v) for k, v in pairs if k != "__p"])
        return self.wsgi(environ, start_response)


app.wsgi_app = RestorePath(app.wsgi_app)

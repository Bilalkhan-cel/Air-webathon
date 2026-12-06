"""Shifa Q entry point.

Local:  python app.py        (opens on http://localhost:5050)
Vercel: the Flask preset finds `app` in this file and sends every request to it.
"""
import os
import sys
from urllib.parse import parse_qsl, urlencode

try:
    from clinic import create_app
except ModuleNotFoundError as e:                      # packages not installed for this Python
    sys.exit(f"Missing package: {e.name}\nInstall them first:  python -m pip install -r requirements.txt")

app = create_app()


class RestorePath:
    """Safety net: if a host rewrites requests to /api/index?__p=<path>, route the original path."""

    def __init__(self, wsgi):
        self.wsgi = wsgi

    def __call__(self, environ, start_response):
        if environ.get("PATH_INFO", "").startswith("/api/index"):
            pairs = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
            real = [v.strip("/") for k, v in pairs if k == "__p" and not v.strip("/").startswith("api/index")]
            environ["PATH_INFO"] = "/" + (real[0] if real else "")
            environ["QUERY_STRING"] = urlencode([(k, v) for k, v in pairs if k != "__p"])
        return self.wsgi(environ, start_response)


app.wsgi_app = RestorePath(app.wsgi_app)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5050"))
    print(f"\n  Shifa Q running on http://localhost:{port}\n"
          "  Patient 03001234567 / Shifa@2026   Doctor 03111234567 / Doctor@2026\n")
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "1") == "1")

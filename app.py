"""Shifa Q entry point.

Local:  python app.py        (opens on http://localhost:5050)
Vercel: imports `app` from this file (see vercel.json).
"""
import os
import sys

try:
    from clinic import create_app
except ModuleNotFoundError as e:                      # packages not installed for this Python
    sys.exit(f"Missing package: {e.name}\nInstall them first:  python -m pip install -r requirements.txt")

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5050"))
    print(f"\n  Shifa Q running on http://localhost:{port}\n"
          "  Patient 03001234567 / Shifa@2026   Doctor 03111234567 / Doctor@2026\n")
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "1") == "1")

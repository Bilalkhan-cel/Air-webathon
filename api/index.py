"""Vercel entry point: every request is rewritten here (see vercel.json) and served by the Flask app."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root, for `clinic`

from clinic import create_app  # noqa: E402

app = create_app()

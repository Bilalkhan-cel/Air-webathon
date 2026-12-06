import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("GROQ_API_KEY", None)          # tests never call the network

from clinic import create_app  # noqa: E402
from clinic.extensions import db  # noqa: E402
from clinic.seed import run  # noqa: E402


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                      "OPENHOME_API_KEY": "k", "OPENHOME_AGENT_ID": "a"})
    with app.app_context():
        run(reset=True, light=True)
        yield app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, phone, pw):
    return client.post("/login", data={"phone": phone, "password": pw})


@pytest.fixture()
def patient(client):
    login(client, "03001234567", "Shifa@2026")
    return client


@pytest.fixture()
def doctor(client):
    login(client, "03111234567", "Doctor@2026")
    return client

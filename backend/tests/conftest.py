import os
import sys

# Allow imports from the backend root when running: pytest tests/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from app import create_app
from extensions import db


@pytest.fixture
def client():
    """Provide a Flask test client backed by an in-memory SQLite database."""
    app = create_app(testing=True)
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()


@pytest.fixture
def add_bill(client):
    """POST a bill to /api/bills; keyword arguments override the default payload."""
    def _add_bill(**overrides):
        payload = {
            "title":        "Team Dinner",
            "total_amount": 90.00,
            "paid_by":      "Alice",
            "group_id":     1,
            "participants": ["Alice", "Bob", "Carol"],
        }
        payload.update(overrides)
        return client.post("/api/bills", json=payload)
    return _add_bill


@pytest.fixture
def register(client):
    """Register a user; returns (headers, user_dict)."""
    def _register(name="Alice", email=None, password="Secret123"):
        email = email or f"{name.lower()}@example.com"
        r = client.post("/api/auth/register", json={
            "email": email, "password": password, "name": name,
        })
        body = r.get_json()
        return {"Authorization": f"Bearer {body['token']}"}, body["user"]
    return _register


@pytest.fixture
def make_group(client):
    """Create a group as the user owning `headers`; returns the group dict."""
    def _make_group(headers, name="Apartment 3B", group_type="Home"):
        r = client.post("/api/groups", json={"name": name, "group_type": group_type}, headers=headers)
        return r.get_json()["group"]
    return _make_group


@pytest.fixture(autouse=True)
def clear_outbox():
    from mailer import OUTBOX
    OUTBOX.clear()
    yield
    OUTBOX.clear()


@pytest.fixture
def join_group(client):
    """Have the user owning `headers` join `group` through its invite code."""
    def _join(group, headers):
        r = client.post(f"/api/invites/{group['invite_code']}/join", headers=headers)
        assert r.status_code in (200, 201)
    return _join


@pytest.fixture
def trio(client, register, make_group, join_group):
    """Alice (admin), Bob and Carol in one group (id 1). Returns a dict."""
    alice_h, alice = register("Alice")
    bob_h, bob = register("Bob")
    carol_h, carol = register("Carol")
    group = make_group(alice_h)
    join_group(group, bob_h)
    join_group(group, carol_h)
    return {
        "group": group, "gid": group["id"],
        "alice_h": alice_h, "bob_h": bob_h, "carol_h": carol_h,
        "alice": alice, "bob": bob, "carol": carol,
    }

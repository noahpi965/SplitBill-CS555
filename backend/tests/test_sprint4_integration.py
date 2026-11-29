"""Sprint 4 integration: one trip through every Sprint 4 feature, end to end."""
import csv
import io

from routes import social


def test_full_sprint4_journey(client, register, monkeypatch):
    # US13 — Alice signs up with Google; Bob uses a password.
    monkeypatch.setitem(social.PROVIDERS, "google", lambda c: {
        "sub": "g-1", "email": "alice@example.com", "name": "Alice"})
    login = client.post("/api/auth/social/google", json={"credential": "ok"}).get_json()
    alice_h = {"Authorization": f"Bearer {login['token']}"}
    bob_h, _ = register("Bob")

    group = client.post("/api/groups", json={"name": "Ski trip", "group_type": "Trip"},
                        headers=alice_h).get_json()["group"]
    gid = group["id"]
    client.post(f"/api/invites/{group['invite_code']}/join", headers=bob_h)

    # US23 — Alice records a categorised bill ("food" is normalised to "Food").
    bill = client.post("/api/bills", headers=alice_h, json={
        "title": "Fondue night", "total_amount": 80, "paid_by": "Alice", "group_id": gid,
        "participants": ["Alice", "Bob"], "category": "food", "date": "2026-10-10",
    }).get_json()["bill"]
    assert bill["category"] == "Food"

    # US34 — Bob is notified about the new bill.
    bob_notes = client.get("/api/notifications", headers=bob_h).get_json()
    assert bob_notes["unread_count"] == 1
    assert bob_notes["notifications"][0]["bill_id"] == bill["id"]

    # US33 — Bob comments on the bill card; Alice is notified.
    client.post(f"/api/bills/{bill['id']}/comments", json={"text": "Looks right!"}, headers=bob_h)
    alice_notes = client.get("/api/notifications", headers=alice_h).get_json()["notifications"]
    assert alice_notes[0]["kind"] == "bill_comment"

    # US32 — they chat about paying.
    client.post(f"/api/groups/{gid}/messages", json={"text": "Paying you now"}, headers=bob_h)
    chat = client.get(f"/api/groups/{gid}/messages", headers=alice_h).get_json()["messages"]
    assert chat[-1]["name"] == "Bob"

    # US30 — Bob reports payment; nothing settles until Alice approves.
    pid = client.post("/api/payments", json={"group_id": gid, "to": "Alice"},
                      headers=bob_h).get_json()["payment"]["id"]
    assert client.get(f"/api/balance?group_id={gid}").get_json()["all_settled"] is False
    approved = client.post(f"/api/payments/{pid}/approve", headers=alice_h).get_json()
    assert approved["all_settled"] is True

    # US36 — Bob's personal analytics show only his 40.00 share.
    mine = client.get("/api/analytics/monthly?year=2026&month=10", headers=bob_h).get_json()
    assert mine["total"] == 40.0 and mine["top_category"] == "Food"

    # US37 — the exported ledger contains the bill and the approved payment.
    raw = client.get(f"/api/groups/{gid}/export", headers=alice_h).get_data(as_text=True)
    rows = list(csv.reader(io.StringIO(raw.lstrip("\ufeff"))))
    assert [r[1] for r in rows[1:]] == ["Bill", "Payment"]
    assert rows[1][2] == "Fondue night" and rows[2][2] == "Bob paid Alice"

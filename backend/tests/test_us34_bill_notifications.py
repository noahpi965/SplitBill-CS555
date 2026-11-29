"""US34: Bill Activity Push Notifications."""


def _notes(client, headers, **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return client.get("/api/notifications" + (f"?{query}" if query else ""), headers=headers).get_json()


def _add(client, trio, headers, title="Dinner"):
    return client.post("/api/bills", headers=headers, json={
        "title": title, "total_amount": 90, "paid_by": "Alice", "group_id": trio["gid"],
        "participants": ["Alice", "Bob", "Carol"],
    }).get_json()["bill"]


class TestUS34BillNotifications:

    def test_adding_a_bill_notifies_every_other_member(self, client, trio):
        bill = _add(client, trio, trio["alice_h"])

        for headers in (trio["bob_h"], trio["carol_h"]):
            notes = _notes(client, headers)["notifications"]
            assert len(notes) == 1
            assert notes[0]["kind"] == "bill_added" and notes[0]["bill_id"] == bill["id"]
            assert "Alice added" in notes[0]["message"] and "$90.00" in notes[0]["message"]
        assert _notes(client, trio["alice_h"])["notifications"] == []  # actor is not notified

    def test_editing_and_deleting_a_bill_notify_members(self, client, trio):
        bill = _add(client, trio, trio["alice_h"])
        client.put(f"/api/bills/{bill['id']}", json={"title": "Dinner v2"}, headers=trio["alice_h"])
        client.delete(f"/api/bills/{bill['id']}", headers=trio["alice_h"])

        kinds = [n["kind"] for n in _notes(client, trio["bob_h"])["notifications"]]

        assert kinds == ["bill_deleted", "bill_updated", "bill_added"]  # newest first

    def test_unread_count_and_mark_as_read(self, client, trio):
        _add(client, trio, trio["alice_h"], "One")
        _add(client, trio, trio["alice_h"], "Two")
        body = _notes(client, trio["bob_h"])
        assert body["unread_count"] == 2

        first = body["notifications"][-1]["id"]
        assert client.post(f"/api/notifications/{first}/read", headers=trio["bob_h"]).status_code == 200

        assert _notes(client, trio["bob_h"])["unread_count"] == 1
        assert len(_notes(client, trio["bob_h"], unread="true")["notifications"]) == 1

    def test_mark_all_read(self, client, trio):
        _add(client, trio, trio["alice_h"])
        _add(client, trio, trio["alice_h"], "Two")

        r = client.post("/api/notifications/read-all", headers=trio["bob_h"])

        assert r.get_json() == {"updated": 2, "unread_count": 0}
        assert _notes(client, trio["bob_h"], unread="true")["notifications"] == []
        assert _notes(client, trio["carol_h"])["unread_count"] == 2  # others untouched

    def test_after_parameter_supports_polling(self, client, trio):
        _add(client, trio, trio["alice_h"], "One")
        latest = _notes(client, trio["bob_h"])["notifications"][0]["id"]
        _add(client, trio, trio["alice_h"], "Two")

        fresh = _notes(client, trio["bob_h"], after=latest)["notifications"]

        assert len(fresh) == 1 and "Two" in fresh[0]["message"]

    def test_notifications_are_private_to_their_owner(self, client, trio):
        _add(client, trio, trio["alice_h"])
        bobs = _notes(client, trio["bob_h"])["notifications"][0]["id"]

        assert client.post(f"/api/notifications/{bobs}/read", headers=trio["carol_h"]).status_code == 404
        assert client.get("/api/notifications").status_code == 401
        assert client.post("/api/notifications/read-all").status_code == 401

    def test_members_of_other_groups_are_not_notified(self, client, register, trio):
        outsider_h, _ = register("Mallory")

        _add(client, trio, trio["alice_h"])

        assert _notes(client, outsider_h)["notifications"] == []

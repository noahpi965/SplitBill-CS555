"""US30: Creditor Payment Approval."""


def _bill(add_bill, gid):
    # Alice paid 90 for everyone -> Bob and Carol each owe Alice 30.
    add_bill(group_id=gid, total_amount=90, paid_by="Alice", participants=["Alice", "Bob", "Carol"])


def _notes(client, headers):
    return client.get("/api/notifications", headers=headers).get_json()


class TestUS30PaymentApproval:

    def test_debtor_submits_payment_and_nothing_settles_yet(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])

        r = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"}, headers=trio["bob_h"])

        assert r.status_code == 201
        payment = r.get_json()["payment"]
        assert (payment["from"], payment["to"], payment["amount"], payment["status"]) == ("Bob", "Alice", 30.0, "pending")
        # Balance is untouched until the creditor approves.
        balance = client.get(f"/api/balance?group_id={trio['gid']}").get_json()
        assert {"from": "Bob", "to": "Alice", "amount": 30.0} in balance["balances"]

    def test_creditor_approves_and_the_debt_is_settled(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]

        r = client.post(f"/api/payments/{pid}/approve", headers=trio["alice_h"])

        assert r.status_code == 200
        body = r.get_json()
        assert body["payment"]["status"] == "approved"
        assert body["settlement"]["amount"] == 30.0
        assert [(b["from"], b["to"]) for b in body["balances"]] == [("Carol", "Alice")]
        history = client.get(f"/api/settlements?group_id={trio['gid']}").get_json()["settlements"]
        assert [(s["from"], s["to"]) for s in history] == [("Bob", "Alice")]

    def test_only_the_creditor_can_approve_or_reject(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]

        for headers in (trio["bob_h"], trio["carol_h"]):
            assert client.post(f"/api/payments/{pid}/approve", headers=headers).status_code == 403
            assert client.post(f"/api/payments/{pid}/reject", headers=headers).status_code == 403
        assert client.post(f"/api/payments/{pid}/approve").status_code == 401

    def test_rejected_payment_leaves_the_debt_open_and_can_be_resubmitted(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]

        r = client.post(f"/api/payments/{pid}/reject", json={"reason": "Not received"}, headers=trio["alice_h"])

        assert r.status_code == 200 and r.get_json()["payment"]["status"] == "rejected"
        assert client.post(f"/api/payments/{pid}/approve", headers=trio["alice_h"]).status_code == 409
        again = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"}, headers=trio["bob_h"])
        assert again.status_code == 201
        notes = client.get("/api/notifications", headers=trio["bob_h"]).get_json()["notifications"]
        assert any("Not received" in n["message"] for n in notes)

    def test_validation_rules(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        post = lambda payload, headers: client.post(  # noqa: E731
            "/api/payments", json={"group_id": trio["gid"], **payload}, headers=headers)

        assert post({"to": "Alice"}, None).status_code == 401
        assert post({"to": "Bob"}, trio["bob_h"]).status_code == 400          # yourself
        assert post({"to": "Bob"}, trio["alice_h"]).status_code == 400        # Alice owes Bob nothing
        assert post({"to": "Alice", "amount": 31}, trio["bob_h"]).status_code == 400  # more than owed
        assert post({"to": "Alice", "amount": -1}, trio["bob_h"]).status_code == 400
        assert post({"to": "Alice", "amount": 10}, trio["bob_h"]).status_code == 201  # partial is fine
        assert post({"to": "Alice"}, trio["bob_h"]).status_code == 409        # one pending at a time

    def test_partial_payment_reduces_but_does_not_clear_the_debt(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice", "amount": 12.5},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]
        client.post(f"/api/payments/{pid}/approve", headers=trio["alice_h"])

        balances = client.get(f"/api/balance?group_id={trio['gid']}").get_json()["balances"]

        assert {"from": "Bob", "to": "Alice", "amount": 17.5} in balances

    def test_debtor_can_cancel_a_pending_payment(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]

        assert client.post(f"/api/payments/{pid}/cancel", headers=trio["alice_h"]).status_code == 403
        assert client.post(f"/api/payments/{pid}/cancel", headers=trio["bob_h"]).status_code == 200
        pending = client.get(f"/api/payments?group_id={trio['gid']}&status=pending", headers=trio["alice_h"])
        assert pending.get_json()["payments"] == []

    def test_listing_flags_what_the_viewer_can_approve(self, client, add_bill, trio):
        _bill(add_bill, trio["gid"])
        client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"}, headers=trio["bob_h"])

        as_alice = client.get(f"/api/payments?group_id={trio['gid']}", headers=trio["alice_h"]).get_json()["payments"][0]
        as_bob = client.get(f"/api/payments?group_id={trio['gid']}", headers=trio["bob_h"]).get_json()["payments"][0]

        assert as_alice["can_approve"] is True and as_alice["can_cancel"] is False
        assert as_bob["can_approve"] is False and as_bob["can_cancel"] is True

    def test_non_members_are_locked_out(self, client, add_bill, register, trio):
        _bill(add_bill, trio["gid"])
        outsider_h, _ = register("Mallory")

        assert client.get(f"/api/payments?group_id={trio['gid']}", headers=outsider_h).status_code == 403
        r = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"}, headers=outsider_h)
        assert r.status_code == 403

    def test_payment_request_and_decision_notify_the_right_person(self, client, trio):
        client.post("/api/bills", headers=trio["alice_h"], json={
            "title": "Dinner", "total_amount": 90, "paid_by": "Alice", "group_id": trio["gid"],
            "participants": ["Alice", "Bob", "Carol"]})  # Bob and Carol owe Alice $30
        pid = client.post("/api/payments", json={"group_id": trio["gid"], "to": "Alice"},
                          headers=trio["bob_h"]).get_json()["payment"]["id"]
        assert any(n["kind"] == "payment_requested" for n in _notes(client, trio["alice_h"])["notifications"])

        client.post(f"/api/payments/{pid}/approve", headers=trio["alice_h"])

        assert any(n["kind"] == "payment_approved" for n in _notes(client, trio["bob_h"])["notifications"])
        assert not any(n["kind"].startswith("payment_") for n in _notes(client, trio["carol_h"])["notifications"])

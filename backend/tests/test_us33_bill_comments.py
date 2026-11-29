"""US33: Comment on Specific Bill Cards."""


def _bill(add_bill, gid, title="Dinner"):
    return add_bill(group_id=gid, title=title, total_amount=90, paid_by="Alice",
                    participants=["Alice", "Bob", "Carol"]).get_json()["bill"]["id"]


def _comment(client, bill_id, headers, text):
    return client.post(f"/api/bills/{bill_id}/comments", json={"text": text}, headers=headers)


class TestUS33BillComments:

    def test_member_comments_on_a_bill_and_others_can_read_it(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])

        r = _comment(client, bill_id, trio["bob_h"], "I only had a salad")

        assert r.status_code == 201
        rows = client.get(f"/api/bills/{bill_id}/comments", headers=trio["alice_h"]).get_json()["comments"]
        assert [(c["name"], c["text"], c["mine"]) for c in rows] == [("Bob", "I only had a salad", False)]

    def test_comments_stay_on_their_own_bill(self, client, add_bill, trio):
        dinner = _bill(add_bill, trio["gid"], "Dinner")
        taxi = _bill(add_bill, trio["gid"], "Taxi")
        _comment(client, dinner, trio["bob_h"], "about dinner")
        _comment(client, taxi, trio["carol_h"], "about taxi")

        assert [c["text"] for c in client.get(f"/api/bills/{dinner}/comments", headers=trio["bob_h"])
                .get_json()["comments"]] == ["about dinner"]
        assert [c["text"] for c in client.get(f"/api/bills/{taxi}/comments", headers=trio["bob_h"])
                .get_json()["comments"]] == ["about taxi"]

    def test_bill_list_reports_comment_counts(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])
        quiet = _bill(add_bill, trio["gid"], "Quiet")
        _comment(client, bill_id, trio["bob_h"], "one")
        _comment(client, bill_id, trio["alice_h"], "two")

        counts = client.get(f"/api/bills?group_id={trio['gid']}").get_json()["comment_counts"]

        assert counts == {str(bill_id): 2} and str(quiet) not in counts

    def test_validation(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])

        assert _comment(client, bill_id, trio["bob_h"], "  ").status_code == 400
        assert _comment(client, bill_id, trio["bob_h"], "x" * 501).status_code == 400
        assert _comment(client, 999, trio["bob_h"], "hi").status_code == 404

    def test_requires_login_and_group_membership(self, client, add_bill, register, trio):
        bill_id = _bill(add_bill, trio["gid"])
        outsider_h, _ = register("Mallory")

        assert _comment(client, bill_id, None, "hi").status_code == 401
        assert _comment(client, bill_id, outsider_h, "hi").status_code == 403
        assert client.get(f"/api/bills/{bill_id}/comments", headers=outsider_h).status_code == 403

    def test_authors_can_delete_only_their_own_comments(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])
        cid = _comment(client, bill_id, trio["bob_h"], "oops").get_json()["comment"]["id"]
        url = f"/api/bills/{bill_id}/comments/{cid}"

        assert client.delete(url, headers=trio["carol_h"]).status_code == 403
        assert client.delete(url, headers=trio["bob_h"]).status_code == 200
        assert client.get(f"/api/bills/{bill_id}/comments", headers=trio["bob_h"]).get_json()["comments"] == []
        assert client.delete(url, headers=trio["bob_h"]).status_code == 404

    def test_deleting_a_bill_removes_its_comments(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])
        _comment(client, bill_id, trio["bob_h"], "bye")

        assert client.delete(f"/api/bills/{bill_id}").status_code == 200

        from models import BillComment
        assert BillComment.query.count() == 0

    def test_commenting_notifies_the_other_members(self, client, add_bill, trio):
        bill_id = _bill(add_bill, trio["gid"])
        _comment(client, bill_id, trio["bob_h"], "I only had a salad")

        alice = client.get("/api/notifications", headers=trio["alice_h"]).get_json()["notifications"]
        bob = client.get("/api/notifications", headers=trio["bob_h"]).get_json()["notifications"]

        assert any(n["kind"] == "bill_comment" and "salad" in n["message"] and n["bill_id"] == bill_id for n in alice)
        assert not any(n["kind"] == "bill_comment" for n in bob)  # no self-notification

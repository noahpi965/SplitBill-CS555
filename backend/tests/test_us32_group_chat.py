"""US32: In-App Group Chat Room."""


def _say(client, gid, headers, text):
    return client.post(f"/api/groups/{gid}/messages", json={"text": text}, headers=headers)


class TestUS32GroupChat:

    def test_member_posts_and_everyone_sees_the_message(self, client, trio):
        r = _say(client, trio["gid"], trio["alice_h"], "Dinner at 7?")

        assert r.status_code == 201
        assert r.get_json()["message"]["name"] == "Alice"
        for headers in (trio["alice_h"], trio["bob_h"]):
            msgs = client.get(f"/api/groups/{trio['gid']}/messages", headers=headers).get_json()["messages"]
            assert [(m["name"], m["text"]) for m in msgs] == [("Alice", "Dinner at 7?")]

    def test_history_is_chronological_and_marks_own_messages(self, client, trio):
        _say(client, trio["gid"], trio["alice_h"], "one")
        _say(client, trio["gid"], trio["bob_h"], "two")
        _say(client, trio["gid"], trio["alice_h"], "three")

        msgs = client.get(f"/api/groups/{trio['gid']}/messages", headers=trio["bob_h"]).get_json()["messages"]

        assert [m["text"] for m in msgs] == ["one", "two", "three"]
        assert [m["mine"] for m in msgs] == [False, True, False]

    def test_after_parameter_returns_only_new_messages_for_polling(self, client, trio):
        first = _say(client, trio["gid"], trio["alice_h"], "one").get_json()["message"]
        _say(client, trio["gid"], trio["bob_h"], "two")

        msgs = client.get(f"/api/groups/{trio['gid']}/messages?after={first['id']}",
                          headers=trio["alice_h"]).get_json()["messages"]

        assert [m["text"] for m in msgs] == ["two"]

    def test_limit_keeps_the_latest_messages(self, client, trio):
        for i in range(5):
            _say(client, trio["gid"], trio["alice_h"], f"m{i}")

        msgs = client.get(f"/api/groups/{trio['gid']}/messages?limit=2", headers=trio["alice_h"]).get_json()["messages"]

        assert [m["text"] for m in msgs] == ["m3", "m4"]

    def test_empty_and_oversized_messages_are_rejected(self, client, trio):
        assert _say(client, trio["gid"], trio["alice_h"], "   ").status_code == 400
        assert _say(client, trio["gid"], trio["alice_h"], "x" * 1001).status_code == 400
        assert client.get(f"/api/groups/{trio['gid']}/messages", headers=trio["alice_h"]).get_json()["messages"] == []

    def test_requires_login_and_membership(self, client, register, trio):
        outsider_h, _ = register("Mallory")
        _say(client, trio["gid"], trio["alice_h"], "secret plans")

        assert _say(client, trio["gid"], None, "hi").status_code == 401
        assert client.get(f"/api/groups/{trio['gid']}/messages").status_code == 401
        assert _say(client, trio["gid"], outsider_h, "hi").status_code == 403
        assert client.get(f"/api/groups/{trio['gid']}/messages", headers=outsider_h).status_code == 403

    def test_chats_are_separate_per_group(self, client, make_group, trio):
        other = make_group(trio["alice_h"], name="Road trip", group_type="Trip")
        _say(client, trio["gid"], trio["alice_h"], "home chat")
        _say(client, other["id"], trio["alice_h"], "trip chat")

        msgs = client.get(f"/api/groups/{other['id']}/messages", headers=trio["alice_h"]).get_json()["messages"]

        assert [m["text"] for m in msgs] == ["trip chat"]

    def test_message_text_is_returned_verbatim_not_interpreted(self, client, trio):
        _say(client, trio["gid"], trio["alice_h"], "<script>alert(1)</script>")

        msgs = client.get(f"/api/groups/{trio['gid']}/messages", headers=trio["alice_h"]).get_json()["messages"]

        assert msgs[0]["text"] == "<script>alert(1)</script>"  # React escapes it when rendering

"""US36: Monthly Personal Spending Analytics."""


def _seed(add_bill, gid):
    # October: Alice's share = 30 (dinner, equal of 90) + 10 (taxi, custom 50/50 of 20)
    add_bill(group_id=gid, title="Dinner", total_amount=90, paid_by="Alice", category="Food",
             participants=["Alice", "Bob", "Carol"], date="2026-10-05")
    add_bill(group_id=gid, title="Taxi", total_amount=20, paid_by="Bob", category="Transport",
             participants=["Alice", "Bob"], date="2026-10-20")
    # Bill Alice isn't part of must not count.
    add_bill(group_id=gid, title="Bob's lunch", total_amount=50, paid_by="Bob", category="Food",
             participants=["Bob", "Carol"], date="2026-10-21")
    # September
    add_bill(group_id=gid, title="Sept groceries", total_amount=20, paid_by="Alice", category="Groceries",
             participants=["Alice", "Bob"], date="2026-09-10")


def _get(client, headers, year=2026, month=10):
    return client.get(f"/api/analytics/monthly?year={year}&month={month}", headers=headers)


class TestUS36PersonalAnalytics:

    def test_totals_use_only_the_users_own_share(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        body = _get(client, trio["alice_h"]).get_json()

        assert body["total"] == 40.0
        assert body["bill_count"] == 2
        assert body["paid_total"] == 90.0          # Alice fronted the dinner
        assert body["user"] == "Alice"

    def test_category_breakdown_has_percentages_and_top_category(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        body = _get(client, trio["alice_h"]).get_json()

        assert body["categories"] == [
            {"category": "Food", "amount": 30.0, "percent": 75.0},
            {"category": "Transport", "amount": 10.0, "percent": 25.0},
        ]
        assert body["top_category"] == "Food"
        assert body["biggest_expense"] == {"title": "Dinner", "category": "Food", "date": "2026-10-05", "amount": 30.0}

    def test_analytics_differ_per_user(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        assert _get(client, trio["bob_h"]).get_json()["total"] == 30 + 10 + 25
        assert _get(client, trio["carol_h"]).get_json()["total"] == 30 + 25

    def test_month_over_month_change(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        body = _get(client, trio["alice_h"]).get_json()

        assert body["previous_total"] == 10.0
        assert body["change_percent"] == 300.0

    def test_six_month_trend_is_oldest_first_and_spans_year_boundaries(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        trend = _get(client, trio["alice_h"], year=2026, month=2).get_json()["trend"]

        assert [(t["year"], t["month"]) for t in trend] == [
            (2025, 9), (2025, 10), (2025, 11), (2025, 12), (2026, 1), (2026, 2)]
        trend = _get(client, trio["alice_h"]).get_json()["trend"]
        assert [(t["label"], t["total"]) for t in trend][-2:] == [("Sep 2026", 10.0), ("Oct 2026", 40.0)]

    def test_empty_month_returns_a_message_and_no_change_percent(self, client, add_bill, trio):
        _seed(add_bill, trio["gid"])

        body = _get(client, trio["alice_h"], month=1).get_json()

        assert body["total"] == 0 and body["bill_count"] == 0 and body["categories"] == []
        assert body["change_percent"] is None
        assert body["message"] == "No personal expenses recorded for this period"

    def test_spending_in_groups_the_user_left_is_excluded_and_groups_are_combined(
            self, client, add_bill, make_group, trio):
        _seed(add_bill, trio["gid"])
        second = make_group(trio["alice_h"], name="Road trip", group_type="Trip")
        add_bill(group_id=second["id"], title="Gas", total_amount=40, paid_by="Alice", category="Transport",
                 participants=["Alice"], date="2026-10-12")

        body = _get(client, trio["alice_h"]).get_json()

        assert body["total"] == 80.0
        assert {g["group"]: g["amount"] for g in body["by_group"]} == {"Apartment 3B": 40.0, "Road trip": 40.0}
        assert _get(client, trio["bob_h"]).get_json()["total"] == 65.0  # Bob is not in the trip group

    def test_requires_login_and_validates_the_month(self, client, trio):
        assert client.get("/api/analytics/monthly").status_code == 401
        assert _get(client, trio["alice_h"], month=13).status_code == 400

    def test_defaults_to_the_current_month(self, client, trio):
        body = client.get("/api/analytics/monthly", headers=trio["alice_h"]).get_json()

        assert 1 <= body["month"] <= 12 and body["total"] == 0

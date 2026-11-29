"""US23: Categorize Expense Items."""


class TestUS23CategorizeExpenses:

    def test_builtin_categories_are_listed_with_icons(self, client):
        body = client.get("/api/categories").get_json()

        names = [c["name"] for c in body["categories"]]
        assert {"Food", "Transport", "Rent", "Utilities", "Entertainment"} <= set(names)
        assert all(c["icon"] for c in body["categories"])

    def test_bill_category_is_normalised_and_defaults_to_general(self, add_bill):
        lower = add_bill(category="food").get_json()["bill"]
        blank = add_bill(category="   ").get_json()["bill"]
        custom = add_bill(category="Pets").get_json()["bill"]

        assert lower["category"] == "Food"      # matched case-insensitively
        assert blank["category"] == "General"   # blank falls back to the default
        assert custom["category"] == "Pets"     # free-text categories still work

    def test_overlong_category_is_rejected(self, add_bill):
        response = add_bill(category="x" * 41)

        assert response.status_code == 400
        assert "category" in response.get_json()["errors"]

    def test_recategorize_an_existing_bill(self, client, add_bill):
        bill_id = add_bill(category="General").get_json()["bill"]["id"]

        response = client.put(f"/api/bills/{bill_id}/category", json={"category": "transport"})

        assert response.status_code == 200
        assert response.get_json()["bill"]["category"] == "Transport"
        assert client.get(f"/api/bills/{bill_id}").get_json()["bill"]["category"] == "Transport"

    def test_recategorize_validates_input(self, client, add_bill):
        bill_id = add_bill().get_json()["bill"]["id"]

        assert client.put(f"/api/bills/{bill_id}/category", json={}).status_code == 400
        assert client.put("/api/bills/999/category", json={"category": "Food"}).status_code == 404

    def test_filter_bills_by_category(self, client, add_bill):
        add_bill(title="Pizza", category="Food")
        add_bill(title="Bus", category="Transport")

        body = client.get("/api/bills?group_id=1&category=food").get_json()

        assert [b["title"] for b in body["bills"]] == ["Pizza"]

    def test_category_totals_per_group_include_custom_categories(self, client, add_bill):
        add_bill(total_amount=40, category="Food")
        add_bill(total_amount=10, category="Food")
        add_bill(total_amount=5, category="Pets")

        rows = {c["name"]: c for c in client.get("/api/categories?group_id=1").get_json()["categories"]}

        assert rows["Food"]["bill_count"] == 2 and rows["Food"]["total"] == 50
        assert rows["Pets"]["bill_count"] == 1
        assert rows["Transport"]["bill_count"] == 0

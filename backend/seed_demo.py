"""Fill a database with demo data (users, a group, categorised bills, chat, ...).

    DATABASE_URL=sqlite:////tmp/splitbill-demo.db python seed_demo.py

Log in afterwards as alice@example.com / bob@example.com / carol@example.com
with the password  Secret123
"""
from datetime import date

from app import create_app


def month_day(months_back, day):
    index = date.today().year * 12 + date.today().month - 1 - months_back
    return date(index // 12, index % 12 + 1, day).isoformat()


def main():
    client = create_app().test_client()

    def signup(name):
        r = client.post("/api/auth/register", json={
            "email": f"{name.lower()}@example.com", "password": "Secret123", "name": name})
        if r.status_code == 409:
            r = client.post("/api/auth/login", json={
                "email": f"{name.lower()}@example.com", "password": "Secret123"})
        return {"Authorization": f"Bearer {r.get_json()['token']}"}

    alice, bob, carol = signup("Alice"), signup("Bob"), signup("Carol")
    group = client.post("/api/groups", json={"name": "Apartment 3B", "group_type": "Home"},
                        headers=alice).get_json()["group"]
    gid = group["id"]
    for headers in (bob, carol):
        client.post(f"/api/invites/{group['invite_code']}/join", headers=headers)

    people = ["Alice", "Bob", "Carol"]
    bills = [
        ("Groceries", 84.30, "Alice", "Groceries", people, 0, 3),
        ("Pizza night", 46.00, "Bob", "Food", people, 0, 8),
        ("Internet", 60.00, "Carol", "Utilities", people, 0, 12),
        ("Uber to airport", 38.50, "Alice", "Transport", ["Alice", "Bob"], 0, 15),
        ("Movie tickets", 36.00, "Bob", "Entertainment", people, 0, 18),
        ("Rent", 1800.00, "Alice", "Rent", people, 1, 1),
        ("Groceries", 91.20, "Carol", "Groceries", people, 1, 9),
        ("Dinner out", 120.00, "Bob", "Food", people, 1, 20),
        ("Rent", 1800.00, "Alice", "Rent", people, 2, 1),
        ("Concert", 210.00, "Carol", "Entertainment", people, 2, 14),
    ]
    first_bill = None
    for title, amount, payer, category, who, back, day in bills:
        r = client.post("/api/bills", headers={"Authorization": {"Alice": alice["Authorization"],
                        "Bob": bob["Authorization"], "Carol": carol["Authorization"]}[payer]}, json={
            "title": title, "total_amount": amount, "paid_by": payer, "group_id": gid,
            "participants": who, "category": category, "date": month_day(back, day)})
        first_bill = first_bill or r.get_json()["bill"]["id"]

    client.post(f"/api/bills/{first_bill}/comments", headers=bob, json={"text": "Did we get oat milk this time?"})
    client.post(f"/api/bills/{first_bill}/comments", headers=alice, json={"text": "Yes! It's on the receipt 🧾"})
    for headers, text in ((alice, "Hey! I added the groceries 🛒"), (bob, "Thanks! I'll pay you back tonight."),
                          (carol, "Can someone check the internet bill?"), (alice, "Done, it's in Group Bills.")):
        client.post(f"/api/groups/{gid}/messages", headers=headers, json={"text": text})
    client.post("/api/payments", headers=bob, json={"group_id": gid, "to": "Alice", "note": "Venmo sent"})
    print(f"Seeded group {gid}. Log in as alice@example.com / Secret123")


if __name__ == "__main__":
    main()

"""US37: Export Group Ledger to CSV."""
import csv
import io


def _rows(response):
    text = response.get_data(as_text=True).lstrip("\ufeff")
    return list(csv.reader(io.StringIO(text)))


def _seed(client, add_bill, gid):
    add_bill(group_id=gid, title="Dinner", total_amount=90, paid_by="Alice", category="Food",
             participants=["Alice", "Bob", "Carol"], date="2026-10-05")
    add_bill(group_id=gid, title="Taxi, airport", total_amount=20, paid_by="Bob", category="Transport",
             participants=["Alice", "Bob"], date="2026-11-02")
    client.post("/api/settlements", json={"group_id": gid, "from": "Carol", "to": "Alice"})


class TestUS37ExportLedgerCsv:

    def test_download_has_csv_headers_and_filename(self, client, add_bill, trio):
        _seed(client, add_bill, trio["gid"])

        r = client.get(f"/api/groups/{trio['gid']}/export", headers=trio["alice_h"])

        assert r.status_code == 200
        assert r.mimetype == "text/csv"
        assert r.headers["Content-Disposition"] == 'attachment; filename="apartment-3b-ledger.csv"'

    def test_ledger_lists_bills_and_payments_chronologically(self, client, add_bill, trio):
        _seed(client, add_bill, trio["gid"])

        rows = _rows(client.get(f"/api/groups/{trio['gid']}/export", headers=trio["bob_h"]))

        assert rows[0] == ["Date", "Type", "Description", "Category", "Paid By", "Amount", "Details", "Status"]
        assert [(r[0], r[1], r[2]) for r in rows[1:3]] == [
            ("2026-10-05", "Bill", "Dinner"), ("2026-11-02", "Bill", "Taxi, airport")]
        dinner = rows[1]
        assert dinner[3:6] == ["Food", "Alice", "90.00"]
        assert dinner[6] == "Alice $30.00; Bob $30.00; Carol $30.00"
        payment = rows[3]
        assert payment[1] == "Payment" and payment[2] == "Carol paid Alice" and payment[5] == "30.00"
        assert payment[7] == "Settled"

    def test_commas_are_quoted_so_the_file_round_trips(self, client, add_bill, trio):
        _seed(client, add_bill, trio["gid"])

        raw = client.get(f"/api/groups/{trio['gid']}/export", headers=trio["alice_h"]).get_data(as_text=True)

        assert '"Taxi, airport"' in raw
        assert len(_rows(client.get(f"/api/groups/{trio['gid']}/export", headers=trio["alice_h"]))[2]) == 8

    def test_date_range_filters_bills(self, client, add_bill, trio):
        _seed(client, add_bill, trio["gid"])

        rows = _rows(client.get(f"/api/groups/{trio['gid']}/export?start=2026-11-01&end=2026-11-30",
                                headers=trio["alice_h"]))

        assert [r[2] for r in rows[1:2]] == ["Taxi, airport"]
        assert all(r[2] != "Dinner" for r in rows)

    def test_invalid_dates_are_rejected(self, client, trio):
        url = f"/api/groups/{trio['gid']}/export"

        assert client.get(url + "?start=10/05/2026", headers=trio["alice_h"]).status_code == 400
        assert client.get(url + "?start=2026-12-01&end=2026-01-01", headers=trio["alice_h"]).status_code == 400

    def test_empty_group_exports_header_only(self, client, trio):
        rows = _rows(client.get(f"/api/groups/{trio['gid']}/export", headers=trio["alice_h"]))

        assert len(rows) == 1

    def test_requires_login_and_membership(self, client, register, trio):
        outsider_h, _ = register("Mallory")
        url = f"/api/groups/{trio['gid']}/export"

        assert client.get(url).status_code == 401
        assert client.get(url, headers=outsider_h).status_code == 403
        assert client.get("/api/groups/999/export", headers=trio["alice_h"]).status_code == 404

    def test_spreadsheet_formulas_in_user_text_are_neutralised(self, client, add_bill, trio):
        add_bill(group_id=trio["gid"], title='=HYPERLINK("http://evil")', total_amount=10,
                 paid_by="Alice", participants=["Alice", "Bob"])

        rows = _rows(client.get(f"/api/groups/{trio['gid']}/export", headers=trio["alice_h"]))

        assert rows[1][2].startswith("'=")

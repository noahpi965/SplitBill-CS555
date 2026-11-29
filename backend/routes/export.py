import csv
import io
import re
from datetime import datetime, timedelta

from flask import Blueprint, Response, jsonify, request

from models import Bill, Settlement
from routes.groups import _auth_group

export_bp = Blueprint("export", __name__)

HEADER = ["Date", "Type", "Description", "Category", "Paid By", "Amount", "Details", "Status"]


def _safe(value):
    """Neutralise spreadsheet formulas (CSV injection) in user-entered text."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _parse_day(raw, field):
    if not raw:
        return None, None
    try:
        return datetime.strptime(raw, "%Y-%m-%d"), None
    except ValueError:
        return None, f"{field} must use YYYY-MM-DD format."


def build_ledger_rows(group_id, start=None, end=None):
    """Chronological ledger entries (bills + settled payments) as CSV rows."""
    entries = []
    for bill in Bill.query.filter_by(group_id=group_id).all():
        entries.append((bill.created_at, 0, bill.id, [
            bill.created_at.date().isoformat(),
            "Bill",
            _safe(bill.title),
            _safe(bill.category),
            _safe(bill.paid_by),
            f"{bill.total_amount:.2f}",
            _safe("; ".join(
                f"{p.user_name} ${p.share:.2f}" + (" (settled)" if p.settled else "")
                for p in bill.participants
            )),
            "Recorded",
        ]))
    for s in Settlement.query.filter_by(group_id=group_id).all():
        entries.append((s.created_at, 1, s.id, [
            s.created_at.date().isoformat(),
            "Payment",
            _safe(f"{s.from_user} paid {s.to_user}"),
            "",
            _safe(s.from_user),
            f"{s.amount:.2f}",
            _safe(f"To {s.to_user}"),
            "Settled",
        ]))
    entries.sort(key=lambda e: (e[0], e[1], e[2]))
    return [
        row for created, _, _, row in entries
        if (start is None or created >= start) and (end is None or created < end)
    ]


# ── US37: Export Group Ledger to CSV ─────────────────────────────────────────
@export_bp.route("/groups/<int:group_id>/export", methods=["GET"])
def export_ledger(group_id):
    """
    Download the group's ledger as a CSV file.
    Query params (optional): ?start=YYYY-MM-DD&end=YYYY-MM-DD  (end is inclusive)
    """
    _, group, _, err = _auth_group(group_id)
    if err:
        return err
    start, error = _parse_day(request.args.get("start"), "start")
    if error:
        return jsonify({"error": error}), 400
    end, error = _parse_day(request.args.get("end"), "end")
    if error:
        return jsonify({"error": error}), 400
    if end:
        end += timedelta(days=1)
    if start and end and start >= end:
        return jsonify({"error": "start must not be after end."}), 400

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(HEADER)
    writer.writerows(build_ledger_rows(group_id, start, end))

    slug = re.sub(r"[^A-Za-z0-9]+", "-", group.name).strip("-").lower() or "group"
    return Response(
        "\ufeff" + out.getvalue(),  # BOM so Excel opens UTF-8 names correctly
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{slug}-ledger.csv"'},
    )

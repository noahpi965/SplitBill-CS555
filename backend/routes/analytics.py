from collections import defaultdict
from datetime import datetime

from flask import Blueprint, jsonify, request

from models import Bill, Group, GroupMember
from routes.auth import current_user

analytics_bp = Blueprint("analytics", __name__)

TREND_MONTHS = 6
MONTH_LABELS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _shift_month(year, month, delta):
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def _month_start(year, month):
    return datetime(year, month, 1)


def _user_shares(user, start, end):
    """Yield (bill, share_cents) for the user's share of bills in their groups."""
    group_ids = [m.group_id for m in GroupMember.query.filter_by(user_id=user.id).all()]
    if not group_ids:
        return
    bills = (
        Bill.query.filter(
            Bill.group_id.in_(group_ids), Bill.created_at >= start, Bill.created_at < end,
        )
        .order_by(Bill.created_at, Bill.id)
        .all()
    )
    for bill in bills:
        for p in bill.participants:
            if p.user_name == user.name:
                yield bill, round(p.share * 100)


# ── US36: Monthly Personal Spending Analytics ────────────────────────────────
@analytics_bp.route("/analytics/monthly", methods=["GET"])
def personal_monthly():
    """
    The signed-in user's own spending (their share of every bill, across all their
    groups) for a month.
    Query params: ?year=<int>&month=<int> (default: current month)
    """
    user = current_user()
    if not user:
        return jsonify({"error": "Not authenticated"}), 401

    now = datetime.utcnow()
    year = request.args.get("year", now.year, type=int)
    month = request.args.get("month", now.month, type=int)
    if not 1 <= month <= 12:
        return jsonify({"error": "month must be between 1 and 12"}), 400
    if not 1 <= year <= 9990:
        return jsonify({"error": "year is out of range"}), 400

    start = _month_start(year, month)
    next_year, next_month = _shift_month(year, month, 1)
    end = _month_start(next_year, next_month)

    category_cents = defaultdict(int)
    group_cents = defaultdict(int)
    paid_cents = 0
    bill_count = 0
    biggest = None
    for bill, cents in _user_shares(user, start, end):
        category_cents[bill.category] += cents
        group_cents[bill.group_id] += cents
        bill_count += 1
        if bill.paid_by == user.name:
            paid_cents += round(bill.total_amount * 100)
        if biggest is None or cents > biggest["cents"]:
            biggest = {"cents": cents, "title": bill.title, "category": bill.category,
                       "date": bill.created_at.date().isoformat()}
    total_cents = sum(category_cents.values())

    categories = [
        {
            "category": c,
            "amount": cents / 100,
            "percent": round(cents / total_cents * 100, 1) if total_cents else 0,
        }
        for c, cents in sorted(category_cents.items(), key=lambda x: (-x[1], x[0]))
    ]

    # Six-month trend ending at the selected month (oldest first).
    first_year, first_month = _shift_month(year, month, -(TREND_MONTHS - 1))
    trend_cents = defaultdict(int)
    for bill, cents in _user_shares(user, _month_start(first_year, first_month), end):
        trend_cents[(bill.created_at.year, bill.created_at.month)] += cents
    trend = []
    for i in range(TREND_MONTHS):
        y, m = _shift_month(first_year, first_month, i)
        trend.append({
            "year": y, "month": m, "label": f"{MONTH_LABELS[m - 1]} {y}",
            "total": trend_cents[(y, m)] / 100,
        })

    prev_y, prev_m = _shift_month(year, month, -1)
    previous_total = trend_cents[(prev_y, prev_m)] / 100
    current_total = total_cents / 100
    change_percent = (
        round((current_total - previous_total) / previous_total * 100, 1) if previous_total else None
    )

    names = {g.id: g.name for g in Group.query.filter(Group.id.in_(list(group_cents) or [0])).all()}
    by_group = [
        {"group_id": gid, "group": names.get(gid, f"Group {gid}"), "amount": cents / 100}
        for gid, cents in sorted(group_cents.items(), key=lambda x: (-x[1], x[0]))
    ]

    body = {
        "year": year,
        "month": month,
        "user": user.name,
        "total": current_total,
        "bill_count": bill_count,
        "paid_total": paid_cents / 100,
        "top_category": categories[0]["category"] if categories else None,
        "biggest_expense": (
            {**{k: v for k, v in biggest.items() if k != "cents"}, "amount": biggest["cents"] / 100}
            if biggest else None
        ),
        "categories": categories,
        "by_group": by_group,
        "trend": trend,
        "previous_total": previous_total,
        "change_percent": change_percent,
    }
    if not bill_count:
        body["message"] = "No personal expenses recorded for this period"
    return jsonify(body), 200

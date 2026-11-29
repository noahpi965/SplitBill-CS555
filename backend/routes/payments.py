from datetime import datetime

from flask import Blueprint, jsonify, request

from extensions import db
from models import PaymentRequest, Settlement
from notify import notify_member_by_name
from routes.bills import _balance_payload, _outstanding_amount, _parse_bool, _simplify_enabled
from routes.groups import _auth_group

payments_bp = Blueprint("payments", __name__)

MAX_NOTE = 200


def _outstanding(group_id, debtor, creditor, simplified):
    return _outstanding_amount(group_id, debtor, creditor, simplified)


def _load_request(payment_id):
    pr = db.session.get(PaymentRequest, payment_id)
    if not pr:
        return None, None, None, (jsonify({"error": "Payment request not found"}), 404)
    user, _, _, err = _auth_group(pr.group_id)
    if err:
        return None, None, None, err
    return pr, user, None, None


# ── US30: Creditor Payment Approval ──────────────────────────────────────────
@payments_bp.route("/payments", methods=["POST"])
def submit_payment():
    """
    The signed-in debtor reports that they paid a creditor.
    Body JSON: { group_id, to, amount?, note?, simplify? }
    Nothing is settled until the creditor approves the request.
    """
    data = request.get_json(silent=True) or {}
    group_id = data.get("group_id")
    if isinstance(group_id, bool) or not isinstance(group_id, int):
        return jsonify({"error": "group_id must be an integer."}), 400
    user, _, _, err = _auth_group(group_id)
    if err:
        return err

    creditor = (data.get("to") or "").strip() if isinstance(data.get("to"), str) else ""
    if not creditor:
        return jsonify({"error": "to is required."}), 400
    debtor = user.name
    if creditor == debtor:
        return jsonify({"error": "You cannot pay yourself."}), 400

    simplified = _simplify_enabled(group_id, _parse_bool(data.get("simplify")))
    outstanding = _outstanding(group_id, debtor, creditor, simplified)
    if outstanding <= 0:
        return jsonify({"error": f"You do not owe {creditor} anything."}), 400

    amount = data.get("amount")
    if amount in (None, ""):
        amount = outstanding
    else:
        try:
            amount = round(float(amount), 2)
        except (TypeError, ValueError):
            return jsonify({"error": "Amount must be a number."}), 400
        if amount <= 0:
            return jsonify({"error": "Amount must be greater than 0."}), 400
        if amount > outstanding + 0.001:
            return jsonify({"error": f"Amount cannot exceed what you owe (${outstanding:.2f})."}), 400

    note = data.get("note") or ""
    if not isinstance(note, str) or len(note.strip()) > MAX_NOTE:
        return jsonify({"error": f"Note must be {MAX_NOTE} characters or fewer."}), 400

    duplicate = PaymentRequest.query.filter_by(
        group_id=group_id, from_user=debtor, to_user=creditor, status="pending",
    ).first()
    if duplicate:
        return jsonify({
            "error": f"You already have a payment waiting for {creditor}'s approval.",
            "payment": duplicate.to_dict(),
        }), 409

    pr = PaymentRequest(
        group_id=group_id, from_user=debtor, to_user=creditor,
        amount=amount, note=note.strip(), simplified=simplified,
    )
    db.session.add(pr)
    notify_member_by_name(
        group_id, creditor, "payment_requested",
        f"{debtor} says they paid you ${amount:.2f} — please approve or reject.",
        exclude_user_id=user.id,
    )
    db.session.commit()
    return jsonify({"message": f"Payment sent to {creditor} for approval", "payment": pr.to_dict()}), 201


@payments_bp.route("/payments", methods=["GET"])
def list_payments():
    """
    Payment requests for a group, newest first.
    Query params: ?group_id=<int>&status=pending|approved|rejected|cancelled
    Each row says whether the signed-in user can approve it (`can_approve`).
    """
    group_id = request.args.get("group_id", type=int)
    if group_id is None:
        return jsonify({"error": "group_id query parameter is required"}), 400
    user, _, _, err = _auth_group(group_id)
    if err:
        return err

    query = PaymentRequest.query.filter_by(group_id=group_id)
    status = request.args.get("status")
    if status:
        if status not in ("pending", "approved", "rejected", "cancelled"):
            return jsonify({"error": "Unknown status filter."}), 400
        query = query.filter_by(status=status)
    rows = query.order_by(PaymentRequest.created_at.desc(), PaymentRequest.id.desc()).all()

    payments = []
    for pr in rows:
        d = pr.to_dict()
        d["can_approve"] = pr.status == "pending" and pr.to_user == user.name
        d["can_cancel"] = pr.status == "pending" and pr.from_user == user.name
        payments.append(d)
    return jsonify({"group_id": group_id, "payments": payments}), 200


@payments_bp.route("/payments/<int:payment_id>/approve", methods=["POST"])
def approve_payment(payment_id):
    pr, user, _, err = _load_request(payment_id)
    if err:
        return err
    if pr.to_user != user.name:
        return jsonify({"error": "Only the person being paid can approve this payment."}), 403
    if pr.status != "pending":
        return jsonify({"error": f"This payment was already {pr.status}."}), 409

    outstanding = _outstanding(pr.group_id, pr.from_user, pr.to_user, pr.simplified)
    if pr.amount > outstanding + 0.001:
        return jsonify({
            "error": f"Balances changed — {pr.from_user} now owes you only ${outstanding:.2f}. "
                     "Reject this request and ask them to resubmit.",
        }), 409

    settlement = Settlement(
        group_id=pr.group_id, from_user=pr.from_user, to_user=pr.to_user, amount=pr.amount,
    )
    db.session.add(settlement)
    db.session.flush()
    pr.status = "approved"
    pr.settlement_id = settlement.id
    pr.resolved_at = datetime.utcnow()
    notify_member_by_name(
        pr.group_id, pr.from_user, "payment_approved",
        f"{pr.to_user} approved your ${pr.amount:.2f} payment.",
        exclude_user_id=user.id,
    )
    db.session.commit()

    payload = _balance_payload(pr.group_id, pr.simplified)
    payload["message"] = "Payment approved and recorded as settled"
    payload["payment"] = pr.to_dict()
    payload["settlement"] = settlement.to_dict()
    return jsonify(payload), 200


@payments_bp.route("/payments/<int:payment_id>/reject", methods=["POST"])
def reject_payment(payment_id):
    """Body JSON: { reason? }"""
    pr, user, _, err = _load_request(payment_id)
    if err:
        return err
    if pr.to_user != user.name:
        return jsonify({"error": "Only the person being paid can reject this payment."}), 403
    if pr.status != "pending":
        return jsonify({"error": f"This payment was already {pr.status}."}), 409

    data = request.get_json(silent=True) or {}
    reason = data.get("reason") if isinstance(data.get("reason"), str) else ""
    pr.status = "rejected"
    pr.resolved_at = datetime.utcnow()
    msg = f"{pr.to_user} rejected your ${pr.amount:.2f} payment."
    if reason.strip():
        msg += f" Reason: {reason.strip()[:150]}"
    notify_member_by_name(pr.group_id, pr.from_user, "payment_rejected", msg, exclude_user_id=user.id)
    db.session.commit()
    return jsonify({"message": "Payment rejected", "payment": pr.to_dict()}), 200


@payments_bp.route("/payments/<int:payment_id>/cancel", methods=["POST"])
def cancel_payment(payment_id):
    pr, user, _, err = _load_request(payment_id)
    if err:
        return err
    if pr.from_user != user.name:
        return jsonify({"error": "Only the person who submitted this payment can cancel it."}), 403
    if pr.status != "pending":
        return jsonify({"error": f"This payment was already {pr.status}."}), 409
    pr.status = "cancelled"
    pr.resolved_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"message": "Payment cancelled", "payment": pr.to_dict()}), 200

from flask import Blueprint, jsonify, request

from extensions import db
from models import Notification
from routes.auth import current_user

notifications_bp = Blueprint("notifications", __name__)


# ── US34: Bill Activity Push Notifications ───────────────────────────────────
@notifications_bp.route("/notifications", methods=["GET"])
def list_notifications():
    """
    Notifications for the signed-in user (newest first).
    Query params: ?unread=true  only unread
                  ?after=<id>   only notifications newer than this id (used for polling)
    """
    user = current_user()
    if not user:
        return jsonify({"error": "Not authenticated"}), 401

    query = Notification.query.filter_by(user_id=user.id)
    if str(request.args.get("unread", "")).lower() in ("1", "true", "yes"):
        query = query.filter_by(read=False)
    after = request.args.get("after", type=int)
    if after:
        query = query.filter(Notification.id > after)
    rows = query.order_by(Notification.id.desc()).limit(50).all()
    unread = Notification.query.filter_by(user_id=user.id, read=False).count()
    return jsonify({"notifications": [n.to_dict() for n in rows], "unread_count": unread}), 200


@notifications_bp.route("/notifications/<int:notification_id>/read", methods=["POST"])
def mark_read(notification_id):
    user = current_user()
    if not user:
        return jsonify({"error": "Not authenticated"}), 401
    n = db.session.get(Notification, notification_id)
    if not n or n.user_id != user.id:
        return jsonify({"error": "Notification not found"}), 404
    n.read = True
    db.session.commit()
    return jsonify({"notification": n.to_dict()}), 200


@notifications_bp.route("/notifications/read-all", methods=["POST"])
def mark_all_read():
    user = current_user()
    if not user:
        return jsonify({"error": "Not authenticated"}), 401
    updated = Notification.query.filter_by(user_id=user.id, read=False).update({"read": True})
    db.session.commit()
    return jsonify({"updated": updated, "unread_count": 0}), 200

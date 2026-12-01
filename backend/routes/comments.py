from flask import Blueprint, jsonify, request

from extensions import db
from models import Bill, BillComment
from notify import notify_group
from routes.groups import _auth_group

comments_bp = Blueprint("comments", __name__)

MAX_COMMENT = 500


def _bill_or_error(bill_id):
    bill = db.session.get(Bill, bill_id)
    if not bill:
        return None, None, (jsonify({"error": "Bill not found"}), 404)
    user, _, _, err = _auth_group(bill.group_id)
    if err:
        return None, None, err
    return bill, user, None


# ── US33: Comment on Specific Bill Cards ─────────────────────────────────────
#Changes made for comments 
@comments_bp.route("/bills/<int:bill_id>/comments", methods=["GET"])
def list_comments(bill_id):
    bill, user, err = _bill_or_error(bill_id)
    if err:
        return err
    rows = BillComment.query.filter_by(bill_id=bill.id).order_by(BillComment.id).all()
    return jsonify({"bill_id": bill.id, "comments": [c.to_dict(user.id) for c in rows]}), 200


@comments_bp.route("/bills/<int:bill_id>/comments", methods=["POST"])
def add_comment(bill_id):
    """Body JSON: { text }"""
    bill, user, err = _bill_or_error(bill_id)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    text = data.get("text")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Comment cannot be empty."}), 400
    if len(text.strip()) > MAX_COMMENT:
        return jsonify({"error": f"Comment must be {MAX_COMMENT} characters or fewer."}), 400

    comment = BillComment(bill_id=bill.id, user_id=user.id, text=text.strip())
    db.session.add(comment)
    notify_group(
        bill.group_id, "bill_comment",
        f'{user.name} commented on "{bill.title}": {comment.text[:80]}',
        exclude_user_id=user.id, bill_id=bill.id,
    )
    db.session.commit()
    return jsonify({"message": "Comment added", "comment": comment.to_dict(user.id)}), 201


@comments_bp.route("/bills/<int:bill_id>/comments/<int:comment_id>", methods=["DELETE"])
def delete_comment(bill_id, comment_id):
    bill, user, err = _bill_or_error(bill_id)
    if err:
        return err
    comment = db.session.get(BillComment, comment_id)
    if not comment or comment.bill_id != bill.id:
        return jsonify({"error": "Comment not found"}), 404
    if comment.user_id != user.id:
        return jsonify({"error": "You can only delete your own comments."}), 403
    db.session.delete(comment)
    db.session.commit()
    return jsonify({"message": "Comment deleted", "id": comment_id}), 200

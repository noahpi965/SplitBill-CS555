from flask import Blueprint, jsonify, request

from extensions import db
from models import ChatMessage
from routes.groups import _auth_group

chat_bp = Blueprint("chat", __name__)

MAX_MESSAGE = 1000
PAGE_SIZE = 100


# ── US32: In-App Group Chat Room ─────────────────────────────────────────────
# Changes made for group chats
@chat_bp.route("/groups/<int:group_id>/messages", methods=["GET"])
def list_messages(group_id):
    """
    Chat history, oldest first.
    Query params: ?after=<message id> returns only newer messages (used for polling);
                  ?limit=<n> (default 100, max 200) keeps the latest n.
    """
    user, _, _, err = _auth_group(group_id)
    if err:
        return err
    after = request.args.get("after", type=int)
    limit = min(max(request.args.get("limit", PAGE_SIZE, type=int), 1), 200)

    query = ChatMessage.query.filter_by(group_id=group_id)
    if after:
        rows = query.filter(ChatMessage.id > after).order_by(ChatMessage.id).limit(limit).all()
    else:
        rows = list(reversed(query.order_by(ChatMessage.id.desc()).limit(limit).all()))
    return jsonify({
        "group_id": group_id,
        "messages": [m.to_dict(user.id) for m in rows],
    }), 200


@chat_bp.route("/groups/<int:group_id>/messages", methods=["POST"])
def post_message(group_id):
    """Body JSON: { text }"""
    user, _, _, err = _auth_group(group_id)
    if err:
        return err
    data = request.get_json(silent=True) or {}
    text = data.get("text")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Message cannot be empty."}), 400
    if len(text.strip()) > MAX_MESSAGE:
        return jsonify({"error": f"Message must be {MAX_MESSAGE} characters or fewer."}), 400

    message = ChatMessage(group_id=group_id, user_id=user.id, text=text.strip())
    db.session.add(message)
    db.session.commit()
    return jsonify({"message": message.to_dict(user.id)}), 201

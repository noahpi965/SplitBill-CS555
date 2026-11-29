"""Create in-app notifications for group members (US34)."""
from extensions import db
from models import GroupMember, Notification, User


def notify_group(group_id, kind, message, exclude_user_id=None, bill_id=None):
    """Notify every member of a group except the person who caused the event."""
    members = GroupMember.query.filter_by(group_id=group_id).all()
    created = 0
    for m in members:
        if exclude_user_id is not None and m.user_id == exclude_user_id:
            continue
        db.session.add(Notification(
            user_id=m.user_id, group_id=group_id, bill_id=bill_id,
            kind=kind, message=message[:300],
        ))
        created += 1
    return created


def notify_member_by_name(group_id, name, kind, message, exclude_user_id=None, bill_id=None):
    """Notify the group member whose display name is `name` (bills reference names)."""
    rows = (
        db.session.query(GroupMember)
        .join(User, User.id == GroupMember.user_id)
        .filter(GroupMember.group_id == group_id, User.name == name)
        .all()
    )
    created = 0
    for m in rows:
        if exclude_user_id is not None and m.user_id == exclude_user_id:
            continue
        db.session.add(Notification(
            user_id=m.user_id, group_id=group_id, bill_id=bill_id,
            kind=kind, message=message[:300],
        ))
        created += 1
    return created

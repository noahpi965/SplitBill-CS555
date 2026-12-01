from datetime import datetime

from extensions import db


class User(db.Model):
    """Registered SplitBill account (US11 / US12)."""
    __tablename__ = "users"

    id            = db.Column(db.Integer, primary_key=True)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    name          = db.Column(db.String(80), nullable=False)
    token         = db.Column(db.String(64), unique=True, nullable=True)
    avatar        = db.Column(db.Text, nullable=True)  # data: URL (US15)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":     self.id,
            "email":  self.email,
            "name":   self.name,
            "avatar": self.avatar,
        }


class PasswordReset(db.Model):
    """One-time password reset token (US14)."""
    __tablename__ = "password_resets"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token      = db.Column(db.String(64), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used       = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Group(db.Model):
    """Expense group such as a trip or a shared home (US16)."""
    __tablename__ = "groups"

    id           = db.Column(db.Integer, primary_key=True)
    name         = db.Column(db.String(80), nullable=False)
    group_type   = db.Column(db.String(20), nullable=False, default="Other")
    invite_code  = db.Column(db.String(32), unique=True, nullable=False)
    simplify_debts = db.Column(db.Boolean, nullable=False, default=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    members = db.relationship(
        "GroupMember",
        backref="group",
        cascade="all, delete-orphan",
        order_by="GroupMember.id",
    )

    def to_dict(self):
        return {
            "id":             self.id,
            "name":           self.name,
            "group_type":     self.group_type,
            "invite_code":    self.invite_code,
            "simplify_debts": self.simplify_debts,
            "member_count":   len(self.members),
            "created_at":     self.created_at.isoformat(),
        }


class GroupMember(db.Model):
    """Membership of a user in a group, with a role (US16-US19)."""
    __tablename__ = "group_members"

    id        = db.Column(db.Integer, primary_key=True)
    group_id  = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    user_id   = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    role      = db.Column(db.String(10), nullable=False, default="Member")
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")

    __table_args__ = (db.UniqueConstraint("group_id", "user_id"),)

    def to_dict(self):
        return {
            "id":        self.id,
            "user_id":   self.user_id,
            "name":      self.user.name,
            "avatar":    self.user.avatar,
            "role":      self.role,
            "joined_at": self.joined_at.isoformat(),
        }


class Bill(db.Model):
    """Represents a shared bill within a group."""
    __tablename__ = "bills"

    id           = db.Column(db.Integer, primary_key=True)
    title        = db.Column(db.String(120), nullable=False)
    total_amount = db.Column(db.Float,   nullable=False)
    paid_by      = db.Column(db.String(80), nullable=False)
    group_id     = db.Column(db.Integer, nullable=False)
    category     = db.Column(db.String(40), nullable=False, default="General")
    split_type   = db.Column(db.String(20), nullable=False, default="equal")
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    participants = db.relationship(
        "BillParticipant",
        backref="bill",
        cascade="all, delete-orphan",
        order_by="BillParticipant.id",
    )

    def to_dict(self):
        return {
            "id":           self.id,
            "title":        self.title,
            "total_amount": self.total_amount,
            "paid_by":      self.paid_by,
            "group_id":     self.group_id,
            "category":     self.category,
            "split_type":   self.split_type,
            "created_at":   self.created_at.isoformat(),
            "participants": [p.to_dict() for p in self.participants],
            "has_settled_participant": any(p.settled for p in self.participants),
        }


class BillParticipant(db.Model):
    """Stores each participant's share of a bill."""
    __tablename__ = "bill_participants"

    id        = db.Column(db.Integer, primary_key=True)
    bill_id   = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False)
    user_name = db.Column(db.String(80), nullable=False)
    share     = db.Column(db.Float, nullable=False)
    settled   = db.Column(db.Boolean, default=False)

    def to_dict(self):
        return {
            "user_name": self.user_name,
            "share":     self.share,
            "settled":   self.settled,
        }


class Settlement(db.Model):
    """Records a pairwise debt that was marked settled (US08)."""
    __tablename__ = "settlements"

    id         = db.Column(db.Integer, primary_key=True)
    group_id   = db.Column(db.Integer, nullable=False)
    from_user  = db.Column(db.String(80), nullable=False)
    to_user    = db.Column(db.String(80), nullable=False)
    amount     = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":         self.id,
            "group_id":   self.group_id,
            "from":       self.from_user,
            "to":         self.to_user,
            "amount":     self.amount,
            "settled_at": self.created_at.isoformat(),
        }


class Reminder(db.Model):
    """Simulated payment-reminder notification (US03)."""
    __tablename__ = "reminders"

    id          = db.Column(db.Integer, primary_key=True)
    group_id    = db.Column(db.Integer, nullable=False)
    from_user   = db.Column(db.String(80), nullable=False)
    to_user     = db.Column(db.String(80), nullable=False)
    amount      = db.Column(db.Float, nullable=False)
    details     = db.Column(db.Text, nullable=False, default="")
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":        self.id,
            "group_id":  self.group_id,
            "from":      self.from_user,
            "to":        self.to_user,
            "amount":    self.amount,
            "details":   self.details,
            "sent_at":   self.created_at.isoformat(),
        }


# ── Sprint 4 models ──────────────────────────────────────────────────────────
class SocialAccount(db.Model):
    """Link between a SplitBill user and a third-party identity (US13)."""
    __tablename__ = "social_accounts"

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    provider    = db.Column(db.String(20), nullable=False)
    provider_id = db.Column(db.String(120), nullable=False)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("provider", "provider_id"),)


class PaymentRequest(db.Model):
    """A debtor's claim that they paid, awaiting the creditor's decision (US30)."""
    __tablename__ = "payment_requests"

    id            = db.Column(db.Integer, primary_key=True)
    group_id      = db.Column(db.Integer, nullable=False)
    from_user     = db.Column(db.String(80), nullable=False)  # debtor (payer)
    to_user       = db.Column(db.String(80), nullable=False)  # creditor (approver)
    amount        = db.Column(db.Float, nullable=False)
    note          = db.Column(db.String(200), nullable=False, default="")
    simplified    = db.Column(db.Boolean, nullable=False, default=False)
    status        = db.Column(db.String(12), nullable=False, default="pending")
    settlement_id = db.Column(db.Integer, nullable=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at   = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            "id":            self.id,
            "group_id":      self.group_id,
            "from":          self.from_user,
            "to":            self.to_user,
            "amount":        self.amount,
            "note":          self.note,
            "status":        self.status,
            "settlement_id": self.settlement_id,
            "created_at":    self.created_at.isoformat(),
            "resolved_at":   self.resolved_at.isoformat() if self.resolved_at else None,
        }


class ChatMessage(db.Model):
    """A message in a group's chat room (US32)."""
    __tablename__ = "chat_messages"

    id         = db.Column(db.Integer, primary_key=True)
    group_id   = db.Column(db.Integer, db.ForeignKey("groups.id"), nullable=False)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    text       = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")

    def to_dict(self, viewer_id=None):
        return {
            "id":         self.id,
            "group_id":   self.group_id,
            "user_id":    self.user_id,
            "name":       self.user.name,
            "avatar":     self.user.avatar,
            "text":       self.text,
            "mine":       viewer_id is not None and viewer_id == self.user_id,
            "created_at": self.created_at.isoformat(),
        }


class BillComment(db.Model):
    """A comment attached to one specific bill (US33)."""
    __tablename__ = "bill_comments"

    id         = db.Column(db.Integer, primary_key=True)
    bill_id    = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    text       = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User")

    def to_dict(self, viewer_id=None):
        return {
            "id":         self.id,
            "bill_id":    self.bill_id,
            "user_id":    self.user_id,
            "name":       self.user.name,
            "avatar":     self.user.avatar,
            "text":       self.text,
            "mine":       viewer_id is not None and viewer_id == self.user_id,
            "created_at": self.created_at.isoformat(),
        }


class Notification(db.Model):
    """In-app notification about bill / payment activity (US34)."""
    __tablename__ = "notifications"

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    group_id   = db.Column(db.Integer, nullable=True)
    bill_id    = db.Column(db.Integer, nullable=True)
    kind       = db.Column(db.String(30), nullable=False)
    message    = db.Column(db.String(300), nullable=False)
    read       = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":         self.id,
            "kind":       self.kind,
            "message":    self.message,
            "group_id":   self.group_id,
            "bill_id":    self.bill_id,
            "read":       self.read,
            "created_at": self.created_at.isoformat(),
        }


from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timezone

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(
        db.String(120), unique=True, nullable=False
    )
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), default="participant")
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )


class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(200))
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    created_by = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )


class WorkshopSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(
        db.Integer, db.ForeignKey("event.id"), nullable=False
    )

    event = db.relationship("Event", backref="sessions")
    
    title = db.Column(db.String(150), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    capacity = db.Column(db.Integer, default=50)
    checkin_code = db.Column(db.String(20), nullable=False)
    code_expires_at = db.Column(db.DateTime)


class Participant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    session_id = db.Column(
        db.Integer, db.ForeignKey("workshop_session.id"),
        nullable=False
    )
    participant_code = db.Column(
        db.String(30), unique=True, nullable=False
    )


class CheckIn(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    participant_id = db.Column(
        db.Integer, db.ForeignKey("participant.id"), nullable=False
    )
    session_id = db.Column(
        db.Integer, db.ForeignKey("workshop_session.id"),
        nullable=False
    )
    checked_by = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    checked_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.UniqueConstraint(
            "participant_id",
            "session_id",
            name="unique_session_checkin"
        ),
    )


class AuditEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False
    )
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc)
    )

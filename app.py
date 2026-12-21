
from flask import (
    Flask, render_template, render_template_string,
    request, redirect, url_for, flash, abort
)

from flask_login import (
    LoginManager, login_user, logout_user,
    login_required, current_user
)

from werkzeug.security import (
    generate_password_hash, check_password_hash
)

import secrets
from datetime import datetime, timedelta
import os

from config import Config
from models import (
    db, User, Event, WorkshopSession,
    Participant, CheckIn, AuditEntry
)

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Home Page
@app.route("/")
def home():
    return """
    <html>
    <body style="background:#0b1220;color:white;
    text-align:center;font-family:Arial;padding:100px">
        <h1 style="color:#28c5e5;font-size:55px">EventSync</h1>
        <h2>Live Workshop Check-In</h2>
        <p>Manage Events. Track Attendance. Stay Connected.</p>
        <a href="/login" style="color:#28c5e5">Login</a>
        |
        <a href="/register" style="color:#28c5e5">Register</a>
    </body>
    </html>
    """


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("All fields are required.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.")
            return redirect(url_for("login"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role="participant"
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash("Account created successfully. Please login.")
            return redirect(url_for("login"))

        except Exception:
            db.session.rollback()
            flash("Registration failed.")
            return redirect(url_for("register"))

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            organizer_email = os.environ.get(
                "ORGANIZER_EMAIL", ""
            ).strip().lower()

            if user.email.strip().lower() == organizer_email:
                user.role = "organizer"
            else:
                user.role = "participant"

            db.session.commit()

            login_user(user)
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# Dashboard
@app.route("/dashboard")
@login_required
def dashboard():
    total_users = User.query.count()
    total_events = Event.query.count()
    total_sessions = WorkshopSession.query.count()
    total_checkins = CheckIn.query.count()

    return render_template_string("""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>EventSync Dashboard</title>

        <style>
            * {
                box-sizing: border-box;
            }

            body {
                margin: 0;
                font-family: Arial, sans-serif;
                background: #0b1120;
                color: white;
            }

            .navbar {
                background: #17243a;
                padding: 20px 6%;
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 15px;
            }

            .logo {
                color: #22d3ee;
                font-size: 25px;
                font-weight: bold;
            }

            .navbar a {
                color: white;
                text-decoration: none;
                margin-left: 20px;
            }

            .container {
                max-width: 1100px;
                margin: 40px auto;
                padding: 0 20px;
            }

            .welcome {
                background: linear-gradient(120deg, #164e63, #17243a);
                padding: 35px;
                border-radius: 15px;
                margin-bottom: 30px;
            }

            .welcome h1 {
                color: #22d3ee;
                margin-top: 0;
            }

            .stats {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 35px;
            }

            .card {
                background: #17243a;
                padding: 25px;
                border-radius: 12px;
                border: 1px solid #263b55;
            }

            .card h3 {
                color: #94a3b8;
                font-size: 15px;
            }

            .card h2 {
                color: #22d3ee;
                font-size: 32px;
                margin-bottom: 0;
            }

            .section-title {
                color: #22d3ee;
                margin-bottom: 18px;
            }

            .links {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
                gap: 15px;
            }

            .link-card {
                background: #17243a;
                padding: 20px;
                border-radius: 10px;
                border: 1px solid #263b55;
            }

            .link-card a {
                color: #22d3ee;
                text-decoration: none;
                font-weight: bold;
            }

            .link-card:hover {
                background: #20334d;
            }

            .footer {
                text-align: center;
                color: #94a3b8;
                padding: 30px;
            }

            @media (max-width: 600px) {
                .navbar {
                    flex-direction: column;
                }

                .navbar a {
                    margin: 8px;
                }
            }
        </style>
    </head>

    <body>

        <div class="navbar">
            <div class="logo">EventSync</div>

            <div>
                <a href="/dashboard">Dashboard</a>
                <a href="/events">Events</a>
                <a href="/sessions">Sessions</a>
                <a href="/logout">Logout</a>
            </div>
        </div>

        <div class="container">

            <div class="welcome">
                <h1>Welcome, {{ name }}!</h1>
                <p>Manage your workshops and attendance in one place.</p>
                <p>Account Role: {{ role }}</p>
            </div>

            <div class="stats">

                <div class="card">
                    <h3>Total Registered Users</h3>
                    <h2>{{ total_users }}</h2>
                </div>

                <div class="card">
                    <h3>Total Events</h3>
                    <h2>{{ total_events }}</h2>
                </div>

                <div class="card">
                    <h3>Workshop Sessions</h3>
                    <h2>{{ total_sessions }}</h2>
                </div>

                <div class="card">
                    <h3>Total Check-ins</h3>
                    <h2>{{ total_checkins }}</h2>
                </div>

            </div>

            <h2 class="section-title">Quick Access</h2>

            <div class="links">

                <div class="link-card">
                    <a href="/events">View All Events</a>
                </div>

                <div class="link-card">
                    <a href="/sessions">View Workshop Sessions</a>
                </div>

                <div class="link-card">
                    <a href="/checkin">Participant Check-in</a>
                </div>

                {% if role == "organizer" %}

                <div class="link-card">
                    <a href="/attendance">View Attendance History</a>
                </div>

                <div class="link-card">
                    <a href="/audit-history">View Audit History</a>
                </div>

                <div class="link-card">
                    <a href="/sessions/create">+ Create Workshop Session</a>
                </div>

                <div class="link-card">
                    <a href="/events/create">+ Create New Event</a>
                </div>

                {% endif %}

            </div>

        </div>

        <div class="footer">
            EventSync - Live Workshop Check-In System
        </div>

    </body>
    </html>
    """,
    name=current_user.name,
    role=current_user.role,
    total_users=total_users,
    total_events=total_events,
    total_sessions=total_sessions,
    total_checkins=total_checkins)



# Create Event - Organizer Only
@app.route("/events/create", methods=["GET", "POST"])
@login_required
def create_event():

    if current_user.role != "organizer":
        abort(403)

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date")

        if not title or not start_date or not end_date:
            flash("Please fill in all required fields.")
            return redirect(url_for("create_event"))

        try:
            start = datetime.fromisoformat(start_date)
            end = datetime.fromisoformat(end_date)

            if end <= start:
                flash("End date must be after start date.")
                return redirect(url_for("create_event"))

            event = Event(
                title=title,
                description=description,
                location=location,
                start_date=start,
                end_date=end,
                created_by=current_user.id
            )

            db.session.add(event)
            db.session.commit()

            flash("Event created successfully!")
            return redirect(url_for("events"))

        except ValueError:
            flash("Invalid date or time.")
        except Exception:
            db.session.rollback()
            flash("Unable to create event. Please try again.")

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Create Event - EventSync</title>
        <style>
            body {
                background:#0b1220;
                color:white;
                font-family:Arial;
                padding:40px;
            }
            .card {
                background:#172438;
                padding:30px;
                max-width:550px;
                border-radius:12px;
            }
            input, textarea {
                width:100%;
                padding:12px;
                margin:10px 0 20px;
                box-sizing:border-box;
                border-radius:7px;
                border:1px solid #34445b;
            }
            button {
                background:#18a9ca;
                color:white;
                padding:13px 25px;
                border:0;
                border-radius:7px;
                cursor:pointer;
            }
            a { color:#28c5e5; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1 style="color:#28c5e5">Create New Event</h1>

            {% with messages = get_flashed_messages() %}
                {% for message in messages %}
                    <p>{{ message }}</p>
                {% endfor %}
            {% endwith %}

            <form method="POST">

                <label>Event Name *</label>
                <input type="text" name="title" required>

                <label>Description</label>
                <textarea name="description" rows="4"></textarea>

                <label>Location</label>
                <input type="text" name="location">

                <label>Start Date & Time *</label>
                <input type="datetime-local"
                       name="start_date" required>

                <label>End Date & Time *</label>
                <input type="datetime-local"
                       name="end_date" required>

                <button type="submit">Create Event</button>

            </form>

            <p><a href="/dashboard">Back to Dashboard</a></p>
        </div>
    </body>
    </html>
    """)


# Event List
@app.route("/events")
@login_required
def events():

    all_events = Event.query.order_by(
        Event.start_date.asc()
    ).all()

    return render_template_string("""
    <html>
    <head>
        <title>Event Directory - EventSync</title>
    </head>

    <body style="background:#0b1220;color:white;
    font-family:Arial;padding:40px">

        <h1 style="color:#28c5e5">Event Directory</h1>

        {% with messages = get_flashed_messages() %}
            {% for message in messages %}
                <p>{{ message }}</p>
            {% endfor %}
        {% endwith %}

        {% if current_user.role == "organizer" %}
        <p><a href="/events/create" style="color:#28c5e5">
        + Create New Event</a></p>
        {% endif %}

        {% if all_events %}
            {% for event in all_events %}
                <div style="background:#172438;padding:20px;
                border-radius:10px;margin:15px 0">

                    <h2>{{ event.title }}</h2>
                    <p>{{ event.description or "No description" }}</p>
                    <p>Location: {{ event.location or "Not specified" }}</p>
                    <p>Start: {{ event.start_date }}</p>
                    <p>End: {{ event.end_date }}</p>

                </div>
            {% endfor %}
        {% else %}
            <p>No events available yet.</p>
        {% endif %}

        <a href="/dashboard" style="color:#28c5e5">
        Back to Dashboard</a>

    </body>
    </html>
    """, all_events=all_events)


# Logout
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have logged out successfully.")
    return redirect(url_for("login"))


@app.route("/sessions/create", methods=["GET", "POST"])
@login_required
def create_session():

    if current_user.role != "organizer":
        abort(403)

    events = Event.query.all()

    if request.method == "POST":
        event_id = request.form.get("event_id")
        title = request.form.get("title")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        capacity = request.form.get("capacity")

        try:
            session = WorkshopSession(
                event_id=int(event_id),
                title=title,
                start_time=datetime.fromisoformat(start_time),
                end_time=datetime.fromisoformat(end_time),
                capacity=int(capacity),
                checkin_code="PENDING"
            )

            if session.end_time <= session.start_time:
                flash("End time must be after start time.")
                return redirect(url_for("create_session"))

            db.session.add(session)
            db.session.commit()

            flash("Workshop session created successfully!")
            return redirect(url_for("sessions"))

        except (ValueError, TypeError):
            db.session.rollback()
            flash("Please enter valid session details.")
            return redirect(url_for("create_session"))

    return render_template("create_session.html", events=events)



@app.route("/sessions")
@login_required
def sessions():
    all_sessions = WorkshopSession.query.all()

    return render_template(
        "sessions.html",
        sessions=all_sessions
    )



@app.route("/sessions/<int:session_id>/generate-code", methods=["POST"])
@login_required
def generate_checkin_code(session_id):

    if current_user.role != "organizer":
        abort(403)

    session = db.session.get(WorkshopSession, session_id)

    if session is None:
        abort(404)

    session.checkin_code = secrets.token_urlsafe(6)
    session.code_expires_at = datetime.now() + timedelta(minutes=5)

    db.session.commit()

    flash("Temporary check-in code generated successfully!")
    return redirect(url_for("sessions"))


@app.route("/checkin", methods=["GET", "POST"])
@login_required
def participant_checkin():

    if request.method == "POST":
        session_id = request.form.get("session_id")
        entered_code = request.form.get("checkin_code", "").strip()

        session = db.session.get(
            WorkshopSession, int(session_id)
        )

        if session is None:
            flash("Workshop session not found.")
            return redirect(url_for("participant_checkin"))

        participant = Participant.query.filter_by(
            user_id=current_user.id,
            session_id=session.id
        ).first()

        if participant is None:
            participant = Participant(
                user_id=current_user.id,
                session_id=session.id,
                participant_code=secrets.token_urlsafe(8)
            )
            db.session.add(participant)
            db.session.flush()

        if CheckIn.query.filter_by(
            participant_id=participant.id,
            session_id=session.id
        ).first():
            flash("You have already checked in!")
            return redirect(url_for("participant_checkin"))

        now = datetime.now()

        if (
            not session.checkin_code
            or session.checkin_code == "PENDING"
            or entered_code != session.checkin_code
            or not session.code_expires_at
            or now > session.code_expires_at
        ):
            db.session.rollback()
            flash("Invalid or expired check-in code.")
            return redirect(url_for("participant_checkin"))

        checkin = CheckIn(
            participant_id=participant.id,
            session_id=session.id,
            checked_by=current_user.id
        )

        db.session.add(checkin)
        db.session.add(AuditEntry(
            user_id=current_user.id,
            action="Participant Check-in",
            details=f"Checked into session {session.title}"
        ))

        db.session.commit()

        flash("Check-in successful! Attendance recorded.")
        return redirect(url_for("participant_checkin"))

    sessions = WorkshopSession.query.all()

    return render_template(
        "checkin.html",
        sessions=sessions
    )


@app.route("/attendance")
@login_required
def attendance():

    if current_user.role != "organizer":
        abort(403)

    records = CheckIn.query.order_by(
        CheckIn.checked_at.desc()
    ).all()

    return render_template(
        "attendance.html",
        records=records
    )


@app.route("/audit-history")
@login_required
def audit_history():

    if current_user.role != "organizer":
        abort(403)

    entries = AuditEntry.query.order_by(
        AuditEntry.created_at.desc()
    ).all()

    return render_template(
        "audit_history.html",
        entries=entries
    )

with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=False)

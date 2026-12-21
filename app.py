from datetime import date, datetime
from functools import wraps
import os
import sqlite3

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "autoconnect-local-development-key"
)
app.config["DATABASE"] = os.path.join(app.root_path, "autoconnect.db")


# Open one database connection for the current request.
def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error):
    connection = g.pop("db", None)
    if connection:
        connection.close()


# Create the tables and add the sample services and staff account.
def init_db():
    connection = db()
    with app.open_resource("schema.sql") as schema:
        connection.executescript(schema.read().decode("utf8"))
    if not connection.execute("SELECT id FROM services LIMIT 1").fetchone():
        connection.executemany(
            "INSERT INTO services (name, description, duration, price) VALUES (?, ?, ?, ?)",
            [
                (
                    "Essential Service",
                    "Oil, filter and multi-point safety check.",
                    "60 min",
                    "35 OMR",
                ),
                (
                    "Full Service",
                    "Comprehensive inspection, oil and filter replacement.",
                    "120 min",
                    "75 OMR",
                ),
                (
                    "Brake Care",
                    "Brake inspection, cleaning and performance check.",
                    "75 min",
                    "45 OMR",
                ),
            ],
        )
        connection.executemany(
            "INSERT INTO offers (title, description, badge) VALUES (?, ?, ?)",
            [
                (
                    "20% off brake care",
                    "Book a brake inspection this month and save on brake care.",
                    "Limited time",
                ),
                (
                    "Free collection check",
                    "Receive a complimentary exterior check at vehicle collection.",
                    "Member benefit",
                ),
            ],
        )
    if not connection.execute(
        "SELECT id FROM users WHERE email = ?", ("staff@autoconnect.test",)
    ).fetchone():
        connection.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
            (
                "Service Manager",
                "staff@autoconnect.test",
                generate_password_hash("AutoConnect123"),
                "staff",
            ),
        )
    connection.commit()


# These checks keep customer and staff pages behind a login.
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def staff_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("role") != "staff":
            flash("Staff access is required for that page.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_current_user():
    return {"current_user": session.get("name"), "user_role": session.get("role")}


@app.route("/")
def home():
    return render_template(
        "home.html",
        services=db().execute("SELECT * FROM services LIMIT 3").fetchall(),
        offers=db().execute("SELECT * FROM offers").fetchall(),
    )


# Account pages
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, password = (
            request.form.get(key, "").strip() for key in ("name", "email", "password")
        )
        if not all((name, email, password)):
            flash("Please complete every field.", "error")
        elif db().execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone():
            flash("That email is already registered. Please sign in instead.", "error")
        else:
            connection = db()
            cursor = connection.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, 'customer')",
                (name, email, generate_password_hash(password)),
            )
            connection.commit()
            session.update(user_id=cursor.lastrowid, name=name, role="customer")
            flash("Welcome to AutoConnect. Add your vehicle to get started.", "success")
            return redirect(url_for("vehicles"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = (
            db()
            .execute(
                "SELECT * FROM users WHERE email = ?",
                (request.form.get("email", "").strip(),),
            )
            .fetchone()
        )
        if user and check_password_hash(
            user["password"], request.form.get("password", "")
        ):
            session.update(user_id=user["id"], name=user["name"], role=user["role"])
            return redirect(
                url_for("staff_dashboard" if user["role"] == "staff" else "dashboard")
            )
        flash("Incorrect email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("home"))


# Customer dashboard and vehicles
@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("role") == "staff":
        return redirect(url_for("staff_dashboard"))
    connection = db()
    appointments = connection.execute(
        """SELECT a.*, v.make || ' ' || v.model AS vehicle, s.name AS service_name
        FROM appointments a JOIN vehicles v ON a.vehicle_id=v.id JOIN services s ON a.service_id=s.id
        WHERE v.user_id=? ORDER BY a.appointment_date, a.appointment_time""",
        (session["user_id"],),
    ).fetchall()
    vehicles = connection.execute(
        "SELECT * FROM vehicles WHERE user_id=?", (session["user_id"],)
    ).fetchall()
    return render_template(
        "dashboard.html", appointments=appointments, vehicles=vehicles
    )


@app.route("/vehicles", methods=["GET", "POST"])
@login_required
def vehicles():
    if request.method == "POST":
        values = [
            request.form.get(key, "").strip()
            for key in ("make", "model", "year", "registration")
        ]
        if not all(values):
            flash("Please complete all vehicle details.", "error")
        else:
            db().execute(
                "INSERT INTO vehicles (user_id, make, model, year, registration) VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], *values),
            )
            db().commit()
            flash("Vehicle added successfully.", "success")
            return redirect(url_for("vehicles"))
    return render_template(
        "vehicles.html",
        vehicles=db()
        .execute("SELECT * FROM vehicles WHERE user_id=?", (session["user_id"],))
        .fetchall(),
    )


# Appointment booking and changes
@app.route("/appointments/new", methods=["GET", "POST"])
@login_required
def appointment_new():
    connection = db()
    vehicles = connection.execute(
        "SELECT * FROM vehicles WHERE user_id=?", (session["user_id"],)
    ).fetchall()
    services = connection.execute("SELECT * FROM services").fetchall()
    if not vehicles:
        flash("Add a vehicle before booking a service.", "error")
        return redirect(url_for("vehicles"))
    if request.method == "POST":
        selected_date = request.form.get("appointment_date", "")
        try:
            valid_date = (
                datetime.strptime(selected_date, "%Y-%m-%d").date() >= date.today()
            )
        except ValueError:
            valid_date = False
        vehicle = connection.execute(
            "SELECT id FROM vehicles WHERE id=? AND user_id=?",
            (request.form.get("vehicle_id"), session["user_id"]),
        ).fetchone()
        if not valid_date or not vehicle or not request.form.get("service_id"):
            flash("Choose a valid future date, vehicle and service.", "error")
        else:
            connection.execute(
                "INSERT INTO appointments (vehicle_id, service_id, appointment_date, appointment_time, notes, status) VALUES (?, ?, ?, ?, ?, 'Booked')",
                (
                    vehicle["id"],
                    request.form["service_id"],
                    selected_date,
                    request.form.get("appointment_time"),
                    request.form.get("notes", "").strip(),
                ),
            )
            connection.commit()
            flash("Your service appointment is confirmed.", "success")
            return redirect(url_for("dashboard"))
    return render_template(
        "appointment_form.html",
        vehicles=vehicles,
        services=services,
        appointment=None,
        min_date=date.today().isoformat(),
    )


@app.route("/appointments/<int:appointment_id>/edit", methods=["GET", "POST"])
@login_required
def appointment_edit(appointment_id):
    connection = db()
    appointment = connection.execute(
        """SELECT a.* FROM appointments a JOIN vehicles v ON a.vehicle_id=v.id
        WHERE a.id=? AND v.user_id=?""",
        (appointment_id, session["user_id"]),
    ).fetchone()
    if not appointment:
        flash("Appointment not found.", "error")
        return redirect(url_for("dashboard"))
    vehicles = connection.execute(
        "SELECT * FROM vehicles WHERE user_id=?", (session["user_id"],)
    ).fetchall()
    services = connection.execute("SELECT * FROM services").fetchall()
    if request.method == "POST":
        connection.execute(
            "UPDATE appointments SET vehicle_id=?, service_id=?, appointment_date=?, appointment_time=?, notes=? WHERE id=?",
            (
                request.form["vehicle_id"],
                request.form["service_id"],
                request.form["appointment_date"],
                request.form["appointment_time"],
                request.form.get("notes", ""),
                appointment_id,
            ),
        )
        connection.commit()
        flash("Appointment rescheduled.", "success")
        return redirect(url_for("dashboard"))
    return render_template(
        "appointment_form.html",
        vehicles=vehicles,
        services=services,
        appointment=appointment,
        min_date=date.today().isoformat(),
    )


@app.post("/appointments/<int:appointment_id>/cancel")
@login_required
def appointment_cancel(appointment_id):
    db().execute(
        """UPDATE appointments SET status='Cancelled' WHERE id=? AND vehicle_id IN
        (SELECT id FROM vehicles WHERE user_id=?)""",
        (appointment_id, session["user_id"]),
    )
    db().commit()
    flash("Appointment cancelled.", "success")
    return redirect(url_for("dashboard"))


@app.route("/services")
def services():
    return render_template(
        "services.html",
        services=db().execute("SELECT * FROM services").fetchall(),
        offers=db().execute("SELECT * FROM offers").fetchall(),
    )


# Staff dashboard and service updates
@app.route("/staff")
@login_required
@staff_required
def staff_dashboard():
    connection = db()
    appointments = connection.execute(
        """SELECT a.*, u.name AS customer, u.email, v.make || ' ' || v.model AS vehicle, v.registration, s.name AS service_name
        FROM appointments a JOIN vehicles v ON a.vehicle_id=v.id JOIN users u ON v.user_id=u.id JOIN services s ON a.service_id=s.id
        ORDER BY a.appointment_date, a.appointment_time"""
    ).fetchall()
    stats = {
        "bookings": len(appointments),
        "customers": connection.execute(
            "SELECT COUNT(*) FROM users WHERE role='customer'"
        ).fetchone()[0],
        "active": connection.execute(
            "SELECT COUNT(*) FROM appointments WHERE status NOT IN ('Collected','Cancelled')"
        ).fetchone()[0],
    }
    return render_template("staff.html", appointments=appointments, stats=stats)


@app.post("/staff/appointments/<int:appointment_id>/status")
@login_required
@staff_required
def update_status(appointment_id):
    status = request.form.get("status")
    if status in {
        "Booked",
        "In service",
        "Ready for collection",
        "Collected",
        "Cancelled",
    }:
        db().execute(
            "UPDATE appointments SET status=? WHERE id=?", (status, appointment_id)
        )
        db().commit()
        flash("Service status updated.", "success")
    return redirect(url_for("staff_dashboard"))


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)

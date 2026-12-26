from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
DB = os.path.join(os.path.dirname(__file__), "portal.db")

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE,
        password TEXT, cgpa REAL, backlogs INTEGER, branch TEXT);
    CREATE TABLE IF NOT EXISTS drives(
        id INTEGER PRIMARY KEY, company TEXT, role TEXT,
        min_cgpa REAL, max_backlogs INTEGER, package_lpa REAL, deadline TEXT);
    CREATE TABLE IF NOT EXISTS notifications(
        id INTEGER PRIMARY KEY, student_id INTEGER, message TEXT, is_read INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS applications(
        id INTEGER PRIMARY KEY, student_id INTEGER, drive_id INTEGER,
        UNIQUE(student_id, drive_id));
    """)
    if conn.execute("SELECT COUNT(*) c FROM drives").fetchone()["c"] == 0:
        conn.executemany("INSERT INTO drives(company,role,min_cgpa,max_backlogs,package_lpa,deadline) VALUES(?,?,?,?,?,?)", [
            ("TechNova", "Data Analyst", 7.5, 0, 8.5, "2027-01-15"),
            ("CloudWorks", "ML Intern", 7.0, 1, 6.0, "2027-01-20"),
            ("DataEdge", "Software Engineer", 8.0, 0, 12.0, "2027-01-25"),
        ])
    conn.commit(); conn.close()

def current_student():
    if "sid" not in session:
        return None
    conn = db()
    s = conn.execute("SELECT * FROM students WHERE id=?", (session["sid"],)).fetchone()
    conn.close()
    return s

def eligible(student, drive):
    return student["cgpa"] >= drive["min_cgpa"] and student["backlogs"] <= drive["max_backlogs"]

@app.route("/")
def home():
    conn = db()
    drives = conn.execute("SELECT * FROM drives ORDER BY deadline").fetchall()
    student = current_student()
    applied = set()
    if student:
        applied = {r["drive_id"] for r in conn.execute(
            "SELECT drive_id FROM applications WHERE student_id=?", (student["id"],))}
    conn.close()
    return render_template("home.html", drives=drives, student=student,
                           applied=applied, eligible=eligible)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        conn = db()
        try:
            cur = conn.execute(
                "INSERT INTO students(name,email,password,cgpa,backlogs,branch) VALUES(?,?,?,?,?,?)",
                (f["name"], f["email"], generate_password_hash(f["password"]),
                 float(f["cgpa"]), int(f["backlogs"]), f["branch"]))
            conn.commit()
            session["sid"] = cur.lastrowid
            return redirect(url_for("home"))
        except sqlite3.IntegrityError:
            flash("Email already registered. Please login.")
        finally:
            conn.close()
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        conn = db()
        s = conn.execute("SELECT * FROM students WHERE email=?",
                         (request.form["email"],)).fetchone()
        conn.close()
        if s and check_password_hash(s["password"], request.form["password"]):
            session["sid"] = s["id"]
            return redirect(url_for("home"))
        flash("Wrong email or password.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/apply/<int:drive_id>", methods=["POST"])
def apply(drive_id):
    student = current_student()
    if not student:
        return redirect(url_for("login"))
    conn = db()
    drive = conn.execute("SELECT * FROM drives WHERE id=?", (drive_id,)).fetchone()
    if drive and eligible(student, drive):
        conn.execute("INSERT OR IGNORE INTO applications(student_id,drive_id) VALUES(?,?)",
                     (student["id"], drive_id))
        conn.commit()
        flash(f"Applied to {drive['company']} successfully!")
    else:
        flash("You are not eligible for this drive.")
    conn.close()
    return redirect(url_for("home"))

@app.route("/admin/add-drive", methods=["GET", "POST"])
def add_drive():
    if request.method == "POST":
        f = request.form
        conn = db()
        cur = conn.execute("INSERT INTO drives(company,role,min_cgpa,max_backlogs,package_lpa,deadline) VALUES(?,?,?,?,?,?)",
                     (f["company"], f["role"], float(f["min_cgpa"]),
                      int(f["max_backlogs"]), float(f["package_lpa"]), f["deadline"]))
        drive = conn.execute("SELECT * FROM drives WHERE id=?", (cur.lastrowid,)).fetchone()
        for s in conn.execute("SELECT * FROM students").fetchall():
            if eligible(s, drive):
                conn.execute("INSERT INTO notifications(student_id,message) VALUES(?,?)",
                             (s["id"], f"New drive: {drive['company']} - {drive['role']} ({drive['package_lpa']} LPA). You are eligible!"))
        conn.commit(); conn.close()
        flash("Drive added.")
        return redirect(url_for("home"))
    return render_template("add_drive.html")



@app.route("/notifications")
def notifications():
    student = current_student()
    if not student:
        return redirect(url_for("login"))
    conn = db()
    rows = conn.execute("SELECT * FROM notifications WHERE student_id=? ORDER BY id DESC",
                        (student["id"],)).fetchall()
    conn.execute("UPDATE notifications SET is_read=1 WHERE student_id=?", (student["id"],))
    conn.commit(); conn.close()
    return render_template("notifications.html", rows=rows, student=student)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)

import os

from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.utils import secure_filename
from db import get_connection
import hashlib

app = Flask(__name__)
app.secret_key = "student_portal_secret_key"
app.config["PROFILE_UPLOAD_FOLDER"] = os.path.join(app.static_folder, "uploads")
_database_initialized = False

os.makedirs(app.config["PROFILE_UPLOAD_FOLDER"], exist_ok=True)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def home_for_role(role):
    if role == "admin":
        return "/admin"
    if role == "faculty":
        return "/faculty"
    return "/dashboard"


def photo_path(photo):
    if not photo:
        return None
    return photo if photo.startswith("uploads/") else f"uploads/{photo}"


def save_profile_photo(file_storage, prefix, identifier):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    _, ext = os.path.splitext(filename)
    target_name = f"{prefix}_{identifier}{ext.lower()}"
    file_storage.save(os.path.join(app.config["PROFILE_UPLOAD_FOLDER"], target_name))
    return photo_path(target_name)


def init_database():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faculty (
            faculty_id   INT PRIMARY KEY AUTO_INCREMENT,
            user_id      INT NOT NULL UNIQUE,
            full_name    VARCHAR(100) NOT NULL,
            employee_id  VARCHAR(20) UNIQUE NOT NULL,
            department   VARCHAR(50),
            designation  VARCHAR(60),
            email        VARCHAR(100),
            phone        VARCHAR(20),
            profile_photo VARCHAR(255),
            FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
        )
    """)
    try:
        cursor.execute("ALTER TABLE students ADD COLUMN profile_photo VARCHAR(255)")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE faculty ADD COLUMN profile_photo VARCHAR(255)")
    except Exception:
        pass
    try:
        cursor.execute("ALTER TABLE users MODIFY role ENUM('student', 'faculty', 'admin') DEFAULT 'student'")
    except Exception:
        pass
    cursor.execute("UPDATE users SET role='student' WHERE role NOT IN ('student', 'faculty', 'admin')")

    faculty_password = hash_password("faculty123")
    cursor.execute(
        "INSERT IGNORE INTO users (username, password, role) VALUES (%s, %s, 'faculty')",
        ("faculty1", faculty_password)
    )
    cursor.execute(
        "UPDATE users SET password=%s, role='faculty' WHERE username=%s",
        (faculty_password, "faculty1")
    )
    cursor.execute("SELECT user_id FROM users WHERE username=%s", ("faculty1",))
    row = cursor.fetchone()
    if row:
        cursor.execute(
            """
            INSERT IGNORE INTO faculty (user_id, full_name, employee_id, department, designation, email, phone)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (row[0], "Dr. Anita Rao", "FAC-1001", "Computer Science", "Professor", "anita.rao@example.com", "9876543210")
        )
    conn.commit()
    cursor.close()
    conn.close()


@app.before_request
def ensure_database_ready():
    global _database_initialized
    if not _database_initialized:
        init_database()
        _database_initialized = True

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = hash_password(request.form["password"])
        try:
            conn = get_connection()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT * FROM users WHERE username=%s AND password=%s",
                (username, password)
            )
            user = cursor.fetchone()
            cursor.close()
            conn.close()
            if user:
                session["user_id"]  = user["user_id"]
                session["role"]     = user["role"]
                session["username"] = user["username"]
                return redirect(home_for_role(user["role"]))
            else:
                return render_template("login.html", error="Invalid username or password")
        except Exception as e:
            return render_template("login.html", error=str(e))
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        role = request.form.get("role", "student")
        username  = request.form["username"]
        password  = hash_password(request.form["password"])
        full_name = request.form["full_name"]
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, %s)", (username, password, role))
            conn.commit()
            user_id = cursor.lastrowid
            if role == "faculty":
                employee_id = request.form["employee_id"]
                dept = request.form["department"]
                designation = request.form["designation"]
                email = request.form.get("email", "")
                phone = request.form.get("phone", "")
                cursor.execute(
                    """
                    INSERT INTO faculty (user_id, full_name, employee_id, department, designation, email, phone)
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (user_id, full_name, employee_id, dept, designation, email, phone)
                )
            else:
                roll_no = request.form["roll_no"]
                dept = request.form["department"]
                batch = request.form["batch_year"]
                cursor.execute(
                    "INSERT INTO students (user_id, full_name, roll_no, department, batch_year) VALUES (%s,%s,%s,%s,%s)",
                    (user_id, full_name, roll_no, dept, batch)
                )
            conn.commit()
            cursor.close()
            conn.close()
            flash("Registration successful! Please login.")
            return redirect("/")
        except Exception as e:
            try:
                conn.rollback()
                cursor.close()
                conn.close()
            except Exception:
                pass
            return render_template("register.html", error=str(e))
    return render_template("register.html")


@app.route("/admin/add_faculty", methods=["GET", "POST"])
def add_faculty():
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    if request.method == "POST":
        username = request.form["username"]
        password = hash_password(request.form["password"])
        full_name = request.form["full_name"]
        employee_id = request.form["employee_id"]
        department = request.form["department"]
        designation = request.form["designation"]
        email = request.form.get("email", "")
        phone = request.form.get("phone", "")
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute("INSERT INTO users (username, password, role) VALUES (%s, %s, 'faculty')", (username, password))
            conn.commit()
            user_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO faculty (user_id, full_name, employee_id, department, designation, email, phone)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (user_id, full_name, employee_id, department, designation, email, phone)
            )
            conn.commit()
            cursor.close()
            conn.close()
            flash("Faculty account created successfully!")
            return redirect("/admin")
        except Exception as e:
            try:
                conn.rollback()
                cursor.close()
                conn.close()
            except Exception:
                pass
            return render_template("add_faculty.html", error=str(e))
    return render_template("add_faculty.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session or session["role"] != "student":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE user_id=%s", (session["user_id"],))
        student = cursor.fetchone()
        cursor.close()
        conn.close()
        return render_template("student_dashboard.html", student=student)
    except Exception as e:
        return render_template("student_dashboard.html", error=str(e))

@app.route("/results")
def results():
    if "user_id" not in session or session["role"] != "student":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE user_id=%s", (session["user_id"],))
        student = cursor.fetchone()
        sid = student["student_id"]

        cursor.execute("""
            SELECT sub.subject_name, r.marks, sub.max_marks,
                   r.exam_type, r.exam_year
            FROM results r
            JOIN subjects sub ON r.subject_id = sub.subject_id
            WHERE r.student_id = %s
            ORDER BY sub.subject_name
        """, (sid,))
        marks = cursor.fetchall()

        total      = sum(m["marks"] for m in marks)
        max_total  = sum(m["max_marks"] for m in marks)
        percentage = round((total / max_total * 100), 2) if max_total else 0

        if percentage >= 90:   grade = "O"
        elif percentage >= 80: grade = "A+"
        elif percentage >= 70: grade = "A"
        elif percentage >= 60: grade = "B+"
        elif percentage >= 50: grade = "B"
        else:                  grade = "F"

        cursor.execute("""
            SELECT s.full_name, SUM(r.marks) AS total_marks,
            (
                SELECT COUNT(*) + 1
                FROM students s2
                JOIN results r2 ON s2.student_id = r2.student_id
                GROUP BY s2.student_id
                HAVING SUM(r2.marks) > SUM(r.marks)
            ) AS student_rank
            FROM students s
            JOIN results r ON s.student_id = r.student_id
            WHERE s.student_id = %s
            GROUP BY s.student_id, s.full_name
        """, (sid,))
        rank_data = cursor.fetchone()
        cursor.close()
        conn.close()
        return render_template("results.html",
                               student=student, marks=marks,
                               total=total, max_total=max_total,
                               percentage=percentage, grade=grade,
                               rank_data=rank_data)
    except Exception as e:
        return render_template("results.html", error=str(e))

@app.route("/admin")
def admin():
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT s.student_id, s.roll_no, s.full_name, s.department,
                   s.batch_year, COALESCE(SUM(r.marks), 0) AS total
            FROM students s
            LEFT JOIN results r ON s.student_id = r.student_id
            GROUP BY s.student_id
            ORDER BY total DESC
        """)
        students = cursor.fetchall()
        cursor.execute("SELECT COUNT(*) AS cnt FROM students")
        count = cursor.fetchone()["cnt"]
        cursor.execute("SELECT COUNT(*) AS cnt FROM faculty")
        faculty_count = cursor.fetchone()["cnt"]
        cursor.execute("SELECT * FROM faculty ORDER BY department, full_name")
        faculties = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template(
            "admin_dashboard.html",
            students=students,
            count=count,
            faculty_count=faculty_count,
            faculties=faculties
        )
    except Exception as e:
        return render_template("admin_dashboard.html", error=str(e))


@app.route("/faculty")
def faculty_dashboard():
    if "user_id" not in session or session["role"] not in ("faculty", "admin"):
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM faculty WHERE user_id=%s", (session["user_id"],))
        faculty = cursor.fetchone()
        if faculty and faculty.get("department"):
            cursor.execute(
                """
                SELECT s.student_id, s.roll_no, s.full_name, s.department,
                       s.batch_year, COALESCE(SUM(r.marks), 0) AS total
                FROM students s
                LEFT JOIN results r ON s.student_id = r.student_id
                WHERE s.department = %s
                GROUP BY s.student_id
                ORDER BY total DESC
                """,
                (faculty["department"],)
            )
            students = cursor.fetchall()
            cursor.execute("SELECT COUNT(*) AS cnt FROM students WHERE department=%s", (faculty["department"],))
            count = cursor.fetchone()["cnt"]
        else:
            cursor.execute(
                """
                SELECT s.student_id, s.roll_no, s.full_name, s.department,
                       s.batch_year, COALESCE(SUM(r.marks), 0) AS total
                FROM students s
                LEFT JOIN results r ON s.student_id = r.student_id
                GROUP BY s.student_id
                ORDER BY total DESC
                """
            )
            students = cursor.fetchall()
            cursor.execute("SELECT COUNT(*) AS cnt FROM students")
            count = cursor.fetchone()["cnt"]
        cursor.close()
        conn.close()
        return render_template("faculty_dashboard.html", faculty=faculty, students=students, count=count)
    except Exception as e:
        return render_template("faculty_dashboard.html", error=str(e))


@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "user_id" not in session or session["role"] not in ("student", "faculty"):
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    role = session["role"]
    table = "students" if role == "student" else "faculty"
    cursor.execute(f"SELECT * FROM {table} WHERE user_id=%s", (session["user_id"],))
    profile = cursor.fetchone()
    if not profile:
        cursor.close()
        conn.close()
        return redirect(home_for_role(role))
    if request.method == "POST":
        photo = save_profile_photo(request.files.get("profile_photo"), role, profile[f"{role}_id"])
        if role == "student":
            values = [request.form["full_name"], request.form["roll_no"], request.form["department"], request.form["batch_year"]]
            query = "UPDATE students SET full_name=%s, roll_no=%s, department=%s, batch_year=%s"
            if photo:
                query += ", profile_photo=%s"
                values.append(photo)
            query += " WHERE student_id=%s"
            values.append(profile["student_id"])
        else:
            values = [request.form["full_name"], request.form["employee_id"], request.form["department"], request.form["designation"], request.form.get("email", ""), request.form.get("phone", "")]
            query = "UPDATE faculty SET full_name=%s, employee_id=%s, department=%s, designation=%s, email=%s, phone=%s"
            if photo:
                query += ", profile_photo=%s"
                values.append(photo)
            query += " WHERE faculty_id=%s"
            values.append(profile["faculty_id"])
        try:
            cursor.execute(query, tuple(values))
            conn.commit()
            flash("Profile updated successfully!")
        except Exception as e:
            flash(str(e))
        cursor.close()
        conn.close()
        return redirect("/profile")
    cursor.close()
    conn.close()
    profile["profile_photo"] = photo_path(profile.get("profile_photo"))
    return render_template("profile.html", profile=profile, role=role)

@app.route("/admin/add_marks", methods=["GET", "POST"])
@app.route("/faculty/add_marks", methods=["GET", "POST"])
def add_marks():
    if "user_id" not in session or session["role"] not in ("admin", "faculty"):
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    faculty_department = None
    if session["role"] == "faculty":
        cursor.execute("SELECT department FROM faculty WHERE user_id=%s", (session["user_id"],))
        faculty = cursor.fetchone()
        faculty_department = faculty["department"] if faculty else None
    if faculty_department:
        cursor.execute("SELECT student_id, full_name, roll_no FROM students WHERE department=%s", (faculty_department,))
        students = cursor.fetchall()
        cursor.execute("SELECT subject_id, subject_name FROM subjects WHERE department=%s ORDER BY subject_name", (faculty_department,))
        subjects = cursor.fetchall()
    else:
        cursor.execute("SELECT student_id, full_name, roll_no FROM students")
        students = cursor.fetchall()
        cursor.execute("SELECT subject_id, subject_name FROM subjects ORDER BY subject_name")
        subjects = cursor.fetchall()
    seen = set()
    unique_subjects = []
    for sub in subjects:
        name = sub.get('subject_name')
        if name not in seen:
            seen.add(name)
            unique_subjects.append(sub)
    subjects = unique_subjects

    if request.method == "POST":
        student_id = request.form["student_id"]
        subject_id = request.form["subject_id"]
        marks      = request.form["marks"]
        exam_type  = request.form["exam_type"]
        exam_year  = request.form["exam_year"]
        try:
            cursor.execute(
                "INSERT INTO results (student_id, subject_id, marks, exam_type, exam_year) VALUES (%s,%s,%s,%s,%s)",
                (student_id, subject_id, marks, exam_type, exam_year)
            )
            conn.commit()
            flash("Marks added successfully!")
        except Exception as e:
            flash(str(e))
        cursor.close()
        conn.close()
        return redirect(home_for_role(session["role"]) + "/add_marks")

    cursor.close()
    conn.close()
    return render_template(
        "add_marks.html",
        students=students,
        subjects=subjects,
        back_url=home_for_role(session["role"]),
        title_label="Faculty" if session["role"] == "faculty" else "Admin"
    )

@app.route("/admin/student_marks/<int:student_id>")
@app.route("/faculty/student_marks/<int:student_id>")
def student_marks(student_id):
    if "user_id" not in session or session["role"] not in ("admin", "faculty"):
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE student_id=%s", (student_id,))
        student = cursor.fetchone()
        if not student:
            cursor.close()
            conn.close()
            return redirect(home_for_role(session["role"]))
        if session["role"] == "faculty":
            cursor.execute("SELECT department FROM faculty WHERE user_id=%s", (session["user_id"],))
            faculty = cursor.fetchone()
            if faculty and faculty.get("department") and student and student.get("department") != faculty.get("department"):
                cursor.close()
                conn.close()
                return redirect("/faculty")
        cursor.execute("""
            SELECT r.result_id, sub.subject_name, r.marks,
                   sub.max_marks, r.exam_type, r.exam_year
            FROM results r
            JOIN subjects sub ON r.subject_id = sub.subject_id
            WHERE r.student_id = %s
            ORDER BY sub.subject_name
        """, (student_id,))
        marks = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template(
            "student_marks.html",
            student=student,
            marks=marks,
            can_edit=session["role"] in ("admin", "faculty"),
            can_delete=session["role"] == "admin",
            back_url=home_for_role(session["role"])
        )
    except Exception as e:
        flash(str(e))
        return redirect(home_for_role(session["role"]))

@app.route("/admin/edit_mark/<int:result_id>", methods=["GET", "POST"])
@app.route("/faculty/edit_mark/<int:result_id>", methods=["GET", "POST"])
def edit_mark(result_id):
    if "user_id" not in session or session["role"] not in ("admin", "faculty"):
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT student_id FROM results WHERE result_id=%s", (result_id,))
    row = cursor.fetchone()
    if not row:
        cursor.close()
        conn.close()
        return redirect(home_for_role(session["role"]))
    if session["role"] == "faculty":
        cursor.execute("SELECT department FROM faculty WHERE user_id=%s", (session["user_id"],))
        faculty = cursor.fetchone()
        cursor.execute("SELECT department FROM students WHERE student_id=%s", (row["student_id"],))
        student = cursor.fetchone()
        if faculty and faculty.get("department") and student and student.get("department") != faculty.get("department"):
            cursor.close()
            conn.close()
            return redirect("/faculty")

    if request.method == "POST":
        new_marks = request.form["marks"]
        exam_type = request.form["exam_type"]
        exam_year = request.form["exam_year"]
        student_id = row["student_id"]
        try:
            cursor.execute(
                "UPDATE results SET marks=%s, exam_type=%s, exam_year=%s WHERE result_id=%s",
                (new_marks, exam_type, exam_year, result_id)
            )
            conn.commit()
            flash("Marks updated successfully!")
        except Exception as e:
            flash(str(e))
        cursor.close()
        conn.close()
        return redirect(f"{home_for_role(session['role'])}/student_marks/{student_id}")

    cursor.execute("""
        SELECT r.result_id, r.marks, r.exam_type, r.exam_year,
               r.student_id, sub.subject_name, sub.max_marks
        FROM results r
        JOIN subjects sub ON r.subject_id = sub.subject_id
        WHERE r.result_id = %s
    """, (result_id,))
    result = cursor.fetchone()
    if not result:
        cursor.close()
        conn.close()
        return redirect(home_for_role(session["role"]))
    cursor.close()
    conn.close()
    return render_template(
        "edit_mark.html",
        result=result,
        back_url=f"{home_for_role(session['role'])}/student_marks/{result['student_id']}"
    )

@app.route("/admin/delete_mark/<int:result_id>")
def delete_mark(result_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT student_id FROM results WHERE result_id=%s", (result_id,))
        row = cursor.fetchone()
        student_id = row["student_id"] if row else None
        cursor.execute("DELETE FROM results WHERE result_id=%s", (result_id,))
        conn.commit()
        cursor.close()
        conn.close()
        flash("Mark record deleted.")
        return redirect(f"/admin/student_marks/{student_id}")
    except Exception as e:
        flash(str(e))
        return redirect("/admin")

@app.route("/admin/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        full_name  = request.form["full_name"]
        roll_no    = request.form["roll_no"]
        department = request.form["department"]
        batch_year = request.form["batch_year"]
        try:
            cursor.execute("""
                UPDATE students
                SET full_name=%s, roll_no=%s, department=%s, batch_year=%s
                WHERE student_id=%s
            """, (full_name, roll_no, department, batch_year, student_id))
            conn.commit()
            flash("Student profile updated successfully!")
        except Exception as e:
            flash(str(e))
        cursor.close()
        conn.close()
        return redirect("/admin")

    cursor.execute("SELECT * FROM students WHERE student_id=%s", (student_id,))
    student = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template("edit_student.html", student=student)

@app.route("/admin/delete_student/<int:student_id>")
def delete_student(student_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM students WHERE student_id=%s", (student_id,))
        row = cursor.fetchone()
        if row:
            cursor.execute("DELETE FROM students WHERE student_id=%s", (student_id,))
            cursor.execute("DELETE FROM users WHERE user_id=%s", (row["user_id"],))
            conn.commit()
            flash("Student deleted successfully.")
        cursor.close()
        conn.close()
    except Exception as e:
        flash(str(e))
    return redirect("/admin")

@app.route("/admin/add_subject", methods=["GET", "POST"])
def add_subject():
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    if request.method == "POST":
        name  = request.form["subject_name"]
        marks = request.form["max_marks"]
        dept  = request.form["department"]
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO subjects (subject_name, max_marks, department) VALUES (%s,%s,%s)",
            (name, marks, dept)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Subject added!")
        return redirect("/admin")
    return render_template("add_subject.html")


@app.route("/admin/edit_faculty/<int:faculty_id>", methods=["GET", "POST"])
def edit_faculty(faculty_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        photo = save_profile_photo(request.files.get("profile_photo"), "faculty", faculty_id)
        values = [request.form["full_name"], request.form["employee_id"], request.form["department"], request.form["designation"], request.form.get("email", ""), request.form.get("phone", "")]
        query = "UPDATE faculty SET full_name=%s, employee_id=%s, department=%s, designation=%s, email=%s, phone=%s"
        if photo:
            query += ", profile_photo=%s"
            values.append(photo)
        query += " WHERE faculty_id=%s"
        values.append(faculty_id)
        try:
            cursor.execute(query, tuple(values))
            conn.commit()
            flash("Faculty profile updated successfully!")
        except Exception as e:
            flash(str(e))
        cursor.close()
        conn.close()
        return redirect("/admin")
    cursor.execute("SELECT * FROM faculty WHERE faculty_id=%s", (faculty_id,))
    faculty = cursor.fetchone()
    cursor.close()
    conn.close()
    if not faculty:
        return redirect("/admin")
    if faculty:
        faculty["profile_photo"] = photo_path(faculty.get("profile_photo"))
    return render_template("edit_faculty.html", faculty=faculty)


@app.route("/admin/delete_faculty/<int:faculty_id>")
def delete_faculty(faculty_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT user_id FROM faculty WHERE faculty_id=%s", (faculty_id,))
        row = cursor.fetchone()
        if row:
            cursor.execute("DELETE FROM faculty WHERE faculty_id=%s", (faculty_id,))
            cursor.execute("DELETE FROM users WHERE user_id=%s", (row["user_id"],))
            conn.commit()
            flash("Faculty deleted successfully.")
        cursor.close()
        conn.close()
    except Exception as e:
        flash(str(e))
    return redirect("/admin")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)

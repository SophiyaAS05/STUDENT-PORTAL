from flask import Flask, render_template, request, redirect, session, flash
from db import get_connection
import hashlib

app = Flask(__name__)
app.secret_key = "student_portal_secret_key"

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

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
                if user["role"] == "admin":
                    return redirect("/admin")
                return redirect("/dashboard")
            else:
                return render_template("login.html", error="Invalid username or password")
        except Exception as e:
            return render_template("login.html", error=str(e))
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username  = request.form["username"]
        password  = hash_password(request.form["password"])
        full_name = request.form["full_name"]
        roll_no   = request.form["roll_no"]
        dept      = request.form["department"]
        batch     = request.form["batch_year"]
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, 'student')",
                (username, password)
            )
            conn.commit()
            user_id = cursor.lastrowid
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
            return render_template("register.html", error=str(e))
    return render_template("register.html")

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
        cursor.close()
        conn.close()
        return render_template("admin_dashboard.html", students=students, count=count)
    except Exception as e:
        return render_template("admin_dashboard.html", error=str(e))

@app.route("/admin/add_marks", methods=["GET", "POST"])
def add_marks():
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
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
        return redirect("/admin/add_marks")

    cursor.close()
    conn.close()
    return render_template("add_marks.html", students=students, subjects=subjects)

@app.route("/admin/student_marks/<int:student_id>")
def student_marks(student_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM students WHERE student_id=%s", (student_id,))
        student = cursor.fetchone()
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
        return render_template("student_marks.html", student=student, marks=marks)
    except Exception as e:
        flash(str(e))
        return redirect("/admin")

@app.route("/admin/edit_mark/<int:result_id>", methods=["GET", "POST"])
def edit_mark(result_id):
    if "user_id" not in session or session["role"] != "admin":
        return redirect("/")
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":
        new_marks = request.form["marks"]
        exam_type = request.form["exam_type"]
        exam_year = request.form["exam_year"]
        cursor.execute("SELECT student_id FROM results WHERE result_id=%s", (result_id,))
        row = cursor.fetchone()
        student_id = row["student_id"] if row else None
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
        return redirect(f"/admin/student_marks/{student_id}")

    cursor.execute("""
        SELECT r.result_id, r.marks, r.exam_type, r.exam_year,
               r.student_id, sub.subject_name, sub.max_marks
        FROM results r
        JOIN subjects sub ON r.subject_id = sub.subject_id
        WHERE r.result_id = %s
    """, (result_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template("edit_mark.html", result=result)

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

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)

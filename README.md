# Student Portal Web App
Flask + MySQL | Python JOC Project

## Project Structure
```
student_portal/
├── app.py                        ← Main Flask app (all routes)
├── db.py                         ← MySQL connection
├── schema.sql                    ← Database setup + sample data
├── requirements.txt
├── static/
│   └── style.css                 ← Complete stylesheet
└── templates/
    ├── base.html                 ← Base layout with navbar
    ├── login.html                ← Login page
    ├── register.html             ← Student registration
    ├── student_dashboard.html    ← Student home page
    ├── faculty_dashboard.html    ← Faculty home page
    ├── results.html              ← Marks + rank display
    ├── admin_dashboard.html      ← Admin: all students ranked
    ├── add_marks.html            ← Admin: enter student marks
    ├── add_faculty.html          ← Admin: create faculty account
    └── add_subject.html          ← Admin: add new subject
```

## Setup Steps

### Step 1 — Install Python packages
```
pip install flask mysql-connector-python
```

### Step 2 — Setup MySQL Database
Open MySQL and run:
```
source schema.sql
```
Or copy-paste the contents of schema.sql in MySQL Workbench.

### Step 3 — Update database password
Open db.py and change:
```python
password="your_password"   # ← put your MySQL root password here
```

### Step 4 — Run the app
```
python app.py
```
Open browser: http://127.0.0.1:5000

## Default Admin Login
- Username: admin
- Password: admin123

## Default Faculty Login
- Username: faculty1
- Password: faculty123

## Routes
| Route               | Method   | Access  | Purpose                        |
|---------------------|----------|---------|--------------------------------|
| /                   | GET/POST | Public  | Login page                     |
| /register           | GET/POST | Public  | Student registration           |
| /dashboard          | GET      | Student | Profile page                   |
| /results            | GET      | Student | Marks + correlated subq rank   |
| /faculty            | GET      | Faculty | Faculty dashboard              |
| /admin              | GET      | Admin   | All students ranked            |
| /admin/add_marks    | GET/POST | Admin   | Enter student marks            |
| /faculty/add_marks  | GET/POST | Faculty | Enter department marks         |
| /admin/add_subject  | GET/POST | Admin   | Add new subject                |
| /admin/add_faculty  | GET/POST | Admin   | Create faculty account         |
| /logout             | GET      | All     | Clear session                  |

## SQL Topics Covered
- DDL: CREATE TABLE with PRIMARY KEY, FOREIGN KEY, ENUM, CHECK
- DML: INSERT, UPDATE
- DQL: SELECT, WHERE, JOIN, GROUP BY, ORDER BY, HAVING
- Aggregate functions: SUM(), COUNT(), COALESCE()
- Correlated Subquery: for rank calculation
- Constraints: NOT NULL, UNIQUE, AUTO_INCREMENT

## Python Topics Covered
- Flask routing and session management
- Jinja2 templates with inheritance
- MySQL connector
- Password hashing with hashlib
- Exception handling (try/except)
- Functions and modules

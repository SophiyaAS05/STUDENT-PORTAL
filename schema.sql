CREATE DATABASE IF NOT EXISTS student_portal;
USE student_portal;

CREATE TABLE IF NOT EXISTS users (
    user_id    INT PRIMARY KEY AUTO_INCREMENT,
    username   VARCHAR(50) UNIQUE NOT NULL,
    password   VARCHAR(255) NOT NULL,
    role       ENUM('student', 'admin') DEFAULT 'student',
    created_at DATETIME DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS students (
    student_id  INT PRIMARY KEY AUTO_INCREMENT,
    user_id     INT NOT NULL,
    full_name   VARCHAR(100) NOT NULL,
    roll_no     VARCHAR(20) UNIQUE NOT NULL,
    department  VARCHAR(50),
    batch_year  YEAR,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS subjects (
    subject_id   INT PRIMARY KEY AUTO_INCREMENT,
    subject_name VARCHAR(100) NOT NULL,
    max_marks    INT DEFAULT 100,
    department   VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS results (
    result_id  INT PRIMARY KEY AUTO_INCREMENT,
    student_id INT NOT NULL,
    subject_id INT NOT NULL,
    marks      INT NOT NULL CHECK (marks >= 0),
    exam_type  ENUM('internal', 'external') DEFAULT 'external',
    exam_year  YEAR,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE
);

INSERT INTO users (username, password, role) VALUES
('admin', SHA2('admin123', 256), 'admin');

INSERT INTO subjects (subject_name, max_marks, department) VALUES
('Python Programming',  100, 'Computer Science'),
('Database Management', 100, 'Computer Science'),
('Web Development',     100, 'Computer Science'),
('Data Structures',     100, 'Computer Science'),
('Mathematics',         100, 'Computer Science');

SELECT
    s.roll_no,
    s.full_name,
    s.department,
    SUM(r.marks) AS total_marks,
    (
        SELECT COUNT(*) + 1
        FROM students s2
        JOIN results r2 ON s2.student_id = r2.student_id
        GROUP BY s2.student_id
        HAVING SUM(r2.marks) > SUM(r.marks)
    ) AS student_rank
FROM students s
JOIN results r ON s.student_id = r.student_id
GROUP BY s.student_id, s.roll_no, s.full_name, s.department
ORDER BY total_marks DESC;

SELECT sub.subject_name, r.marks, sub.max_marks
FROM results r
JOIN subjects sub ON r.subject_id = sub.subject_id
WHERE r.student_id = 1;
select * from users;
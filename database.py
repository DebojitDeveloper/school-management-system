from contextlib import contextmanager
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "school_management.db"


def get_db_path() -> str:
    if os.environ.get("DATABASE_PATH"):
        return os.environ["DATABASE_PATH"]
    # Vercel's serverless filesystem is read-only except for /tmp
    if os.environ.get("VERCEL"):
        return "/tmp/school_management.db"
    return str(DEFAULT_DB_PATH)


def connect_db() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db():
    conn = connect_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS app_meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    roll_no INTEGER,
    class TEXT,
    section TEXT,
    phone TEXT,
    address TEXT
);

CREATE TABLE IF NOT EXISTS teachers (
    teacher_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    subject TEXT,
    phone TEXT,
    email TEXT
);

CREATE TABLE IF NOT EXISTS attendance (
    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    attendance_date TEXT NOT NULL,
    status TEXT,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    UNIQUE (student_id, attendance_date)
);

CREATE TABLE IF NOT EXISTS fees (
    fee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    amount REAL,
    payment_date TEXT,
    payment_status TEXT,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS examinations (
    exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    exam_name TEXT,
    subject TEXT,
    marks_obtained REAL,
    total_marks REAL,
    exam_date TEXT,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);
"""

SAMPLE_STUDENTS = [
    ("Aarav Sharma", 1, "10", "A", "9876543210", "12 Park Street, Kolkata"),
    ("Priya Nair", 2, "10", "A", "9876543211", "45 MG Road, Kochi"),
    ("Rohan Patel", 3, "10", "B", "9876543212", "78 CG Road, Ahmedabad"),
    ("Ananya Roy", 4, "9", "A", "9876543213", "23 Salt Lake, Kolkata"),
    ("Kabir Verma", 5, "9", "B", "9876543214", "91 Civil Lines, Jaipur"),
    ("Sneha Iyer", 6, "8", "A", "9876543215", "16 Adyar Lane, Chennai"),
    ("Arjun Mehta", 7, "8", "B", "9876543216", "54 Linking Road, Mumbai"),
    ("Diya Das", 8, "10", "A", "9876543217", "30 Ballygunge Place, Kolkata"),
]

SAMPLE_TEACHERS = [
    ("Dr. Meera Sen", "Mathematics", "9830011223", "meera.sen@greenvalley.edu"),
    ("Rajesh Kulkarni", "Physics", "9830011224", "rajesh.k@greenvalley.edu"),
    ("Sunita Banerjee", "English", "9830011225", "sunita.b@greenvalley.edu"),
    ("Vikram Rao", "Computer Science", "9830011226", "vikram.r@greenvalley.edu"),
    ("Neha Kapoor", "Chemistry", "9830011227", "neha.k@greenvalley.edu"),
]

SAMPLE_ATTENDANCE = [
    (1, "2026-12-28", "Present"),
    (2, "2026-12-28", "Present"),
    (3, "2026-12-28", "Late"),
    (4, "2026-12-28", "Present"),
    (5, "2026-12-28", "Absent"),
    (6, "2026-12-28", "Present"),
    (7, "2026-12-28", "Present"),
    (8, "2026-12-28", "Present"),
    (1, "2026-12-27", "Present"),
    (2, "2026-12-27", "Absent"),
    (3, "2026-12-27", "Present"),
    (4, "2026-12-27", "Present"),
]

SAMPLE_FEES = [
    (1, 15000.00, "2026-12-05", "Paid"),
    (2, 15000.00, "2026-12-06", "Paid"),
    (3, 15000.00, "2026-12-10", "Pending"),
    (4, 13500.00, "2026-12-08", "Paid"),
    (5, 13500.00, "2026-12-15", "Partial"),
    (6, 12000.00, "2026-12-04", "Paid"),
    (7, 12000.00, "2026-12-18", "Pending"),
    (8, 15000.00, "2026-12-02", "Paid"),
]

SAMPLE_EXAMINATIONS = [
    (1, "Term 1 Final", "Mathematics", 92, 100, "2026-11-18"),
    (2, "Term 1 Final", "Physics", 88, 100, "2026-11-20"),
    (3, "Term 1 Final", "English", 79, 100, "2026-11-22"),
    (4, "Term 1 Final", "Computer Science", 95, 100, "2026-11-24"),
    (5, "Term 1 Final", "Chemistry", 74, 100, "2026-11-26"),
    (6, "Term 1 Final", "Mathematics", 84, 100, "2026-11-18"),
    (7, "Term 1 Final", "Physics", 68, 100, "2026-11-20"),
    (8, "Term 1 Final", "English", 91, 100, "2026-11-22"),
    (1, "Term 1 Final", "Computer Science", 96, 100, "2026-11-24"),
    (2, "Term 1 Final", "Chemistry", 86, 100, "2026-11-26"),
]


def seed_sample_data(conn: sqlite3.Connection) -> None:
    conn.executemany(
        """
        INSERT INTO students (name, roll_no, class, section, phone, address)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        SAMPLE_STUDENTS,
    )
    conn.executemany(
        """
        INSERT INTO teachers (name, subject, phone, email)
        VALUES (?, ?, ?, ?)
        """,
        SAMPLE_TEACHERS,
    )
    conn.executemany(
        """
        INSERT INTO attendance (student_id, attendance_date, status)
        VALUES (?, ?, ?)
        """,
        SAMPLE_ATTENDANCE,
    )
    conn.executemany(
        """
        INSERT INTO fees (student_id, amount, payment_date, payment_status)
        VALUES (?, ?, ?, ?)
        """,
        SAMPLE_FEES,
    )
    conn.executemany(
        """
        INSERT INTO examinations (
            student_id, exam_name, subject, marks_obtained, total_marks, exam_date
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        SAMPLE_EXAMINATIONS,
    )
    conn.execute(
        "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('seeded', '1')"
    )


def init_db() -> None:
    db_file = Path(get_db_path())
    db_file.parent.mkdir(parents=True, exist_ok=True)
    with get_db() as conn:
        conn.executescript(SCHEMA_SQL)
        row = conn.execute(
            "SELECT value FROM app_meta WHERE key = 'seeded'"
        ).fetchone()
        if row is None:
            seed_sample_data(conn)


def reset_demo_data() -> None:
    with get_db() as conn:
        conn.executescript(
            """
            DELETE FROM examinations;
            DELETE FROM fees;
            DELETE FROM attendance;
            DELETE FROM teachers;
            DELETE FROM students;
            DELETE FROM sqlite_sequence
                WHERE name IN ('students', 'teachers', 'attendance', 'fees', 'examinations');
            """
        )
        seed_sample_data(conn)


if __name__ == "__main__":
    init_db()
    print(f"SQLite database ready at: {get_db_path()}")

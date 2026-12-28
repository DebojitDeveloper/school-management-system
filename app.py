import csv
import io
import os
import sqlite3
from pathlib import Path
from flask import Flask, Response, jsonify, render_template, request
from database import get_db, get_db_path, init_db, reset_demo_data

BASE_DIR = Path(__file__).resolve().parent
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static"),
)

# Matches your original Tkinter TABLES configuration, extended with UI metadata
TABLES = {
    "students": {
        "label": "Students",
        "singular": "Student",
        "table": "students",
        "pk": "student_id",
        "fields": [
            {"name": "name", "label": "Full Name", "type": "text", "placeholder": "e.g. Aarav Sharma"},
            {"name": "roll_no", "label": "Roll No", "type": "number", "placeholder": "e.g. 9", "step": "1", "min": "1"},
            {"name": "class", "label": "Class", "type": "text", "placeholder": "e.g. 10"},
            {"name": "section", "label": "Section", "type": "text", "placeholder": "e.g. A"},
            {"name": "phone", "label": "Phone", "type": "tel", "placeholder": "e.g. 9876543210"},
            {"name": "address", "label": "Address", "type": "text", "placeholder": "City, street address"},
        ],
        "has_student_join": False,
    },
    "teachers": {
        "label": "Teachers",
        "singular": "Teacher",
        "table": "teachers",
        "pk": "teacher_id",
        "fields": [
            {"name": "name", "label": "Full Name", "type": "text", "placeholder": "e.g. Dr. Meera Sen"},
            {"name": "subject", "label": "Subject", "type": "text", "placeholder": "e.g. Mathematics"},
            {"name": "phone", "label": "Phone", "type": "tel", "placeholder": "e.g. 9830011223"},
            {"name": "email", "label": "Email", "type": "email", "placeholder": "e.g. name@school.edu"},
        ],
        "has_student_join": False,
    },
    "attendance": {
        "label": "Attendance",
        "singular": "Attendance",
        "table": "attendance",
        "pk": "attendance_id",
        "fields": [
            {"name": "student_id", "label": "Student", "type": "student_select"},
            {"name": "attendance_date", "label": "Date", "type": "date"},
            {"name": "status", "label": "Status", "type": "select", "options": ["Present", "Absent", "Late"]},
        ],
        "has_student_join": True,
    },
    "fees": {
        "label": "Fees",
        "singular": "Fee",
        "table": "fees",
        "pk": "fee_id",
        "fields": [
            {"name": "student_id", "label": "Student", "type": "student_select"},
            {"name": "amount", "label": "Amount (₹)", "type": "number", "placeholder": "e.g. 15000", "step": "0.01", "min": "0"},
            {"name": "payment_date", "label": "Payment Date", "type": "date"},
            {"name": "payment_status", "label": "Status", "type": "select", "options": ["Paid", "Pending", "Partial"]},
        ],
        "has_student_join": True,
    },
    "examinations": {
        "label": "Examinations",
        "singular": "Examination",
        "table": "examinations",
        "pk": "exam_id",
        "fields": [
            {"name": "student_id", "label": "Student", "type": "student_select"},
            {"name": "exam_name", "label": "Exam Name", "type": "text", "placeholder": "e.g. Term 1 Final"},
            {"name": "subject", "label": "Subject", "type": "text", "placeholder": "e.g. Mathematics"},
            {"name": "marks_obtained", "label": "Marks Obtained", "type": "number", "placeholder": "e.g. 88", "step": "0.01", "min": "0"},
            {"name": "total_marks", "label": "Total Marks", "type": "number", "placeholder": "e.g. 100", "step": "0.01", "min": "1"},
            {"name": "exam_date", "label": "Exam Date", "type": "date"},
        ],
        "has_student_join": True,
    },
}

def is_read_only() -> bool:
    return os.environ.get("READ_ONLY", "0").strip().lower() in ("1", "true", "yes")


def read_only_response():
    return jsonify({"error": "This is a view-only version. Changes are disabled."}), 403


# Ensure database exists & is seeded on first import and after cold resets
init_db()


@app.before_request
def ensure_db_ready():
    if not Path(get_db_path()).exists():
        init_db()


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def validate_and_extract(entity: str, payload: dict):
    config = TABLES[entity]
    values = {}

    for field in config["fields"]:
        name = field["name"]
        raw = payload.get(name, "")
        val = str(raw).strip() if raw is not None else ""
        if val == "":
            return None, f"Please fill in '{field['label']}'."

        ftype = field["type"]
        if ftype == "student_select":
            try:
                values[name] = int(val)
            except ValueError:
                return None, "Please select a valid student."
        elif ftype == "number":
            try:
                num = float(val)
                if num < 0:
                    return None, f"'{field['label']}' cannot be negative."
                if name == "roll_no":
                    values[name] = int(num)
                else:
                    values[name] = round(num, 2)
            except ValueError:
                return None, f"'{field['label']}' must be a valid number."
        else:
            values[name] = val

    if entity == "examinations":
        if values["total_marks"] <= 0:
            return None, "Total Marks must be greater than 0."
        if values["marks_obtained"] > values["total_marks"]:
            return None, "Marks Obtained cannot exceed Total Marks."

    if entity == "fees" and values["amount"] <= 0:
        return None, "Fee amount must be greater than 0."

    return values, None


def format_db_error(entity: str, err: Exception) -> str:
    msg = str(err)
    if "UNIQUE constraint failed" in msg and entity == "attendance":
        return "Attendance for this student on the selected date already exists."
    if "FOREIGN KEY constraint failed" in msg:
        return "Selected student does not exist. Please pick a valid student."
    return msg


def fetch_records(entity: str, keyword: str = ""):
    config = TABLES[entity]
    table = config["table"]
    pk = config["pk"]
    field_names = [f["name"] for f in config["fields"]]

    with get_db() as conn:
        if config["has_student_join"]:
            select_cols = ", ".join(f"t.`{f}`" for f in field_names)
            base_sql = (
                f"SELECT t.`{pk}`, {select_cols}, s.name AS student_name "
                f"FROM `{table}` t "
                f"LEFT JOIN students s ON t.student_id = s.student_id"
            )
            if keyword:
                conds = [f"CAST(t.`{f}` AS TEXT) LIKE ?" for f in field_names]
                conds.append("COALESCE(s.name, '') LIKE ?")
                params = [f"%{keyword}%"] * len(conds)
                sql = f"{base_sql} WHERE {' OR '.join(conds)} ORDER BY t.`{pk}` DESC"
                rows = conn.execute(sql, params).fetchall()
            else:
                sql = f"{base_sql} ORDER BY t.`{pk}` DESC"
                rows = conn.execute(sql).fetchall()
        else:
            base_sql = f"SELECT * FROM `{table}`"
            if keyword:
                conds = [f"CAST(`{f}` AS TEXT) LIKE ?" for f in field_names]
                params = [f"%{keyword}%"] * len(conds)
                sql = f"{base_sql} WHERE {' OR '.join(conds)} ORDER BY `{pk}` DESC"
                rows = conn.execute(sql, params).fetchall()
            else:
                sql = f"{base_sql} ORDER BY `{pk}` DESC"
                rows = conn.execute(sql).fetchall()

    return [dict(row) for row in rows]


@app.route("/")
def index():
    return render_template("index.html", tables=TABLES, read_only=is_read_only())


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "read_only": is_read_only()})


@app.route("/api/dashboard")
def dashboard():
    with get_db() as conn:
        counts = {}
        for key, config in TABLES.items():
            counts[key] = conn.execute(
                f"SELECT COUNT(*) FROM `{config['table']}`"
            ).fetchone()[0]

        # Attendance breakdown
        att_rows = conn.execute(
            "SELECT status, COUNT(*) AS cnt FROM attendance GROUP BY status"
        ).fetchall()
        att_stats = {"Present": 0, "Absent": 0, "Late": 0}
        for row in att_rows:
            if row["status"] in att_stats:
                att_stats[row["status"]] = row["cnt"]
        total_att = sum(att_stats.values())
        att_rate = (
            round(((att_stats["Present"] + att_stats["Late"]) / total_att) * 100, 1)
            if total_att
            else 0
        )

        # Fee collection summary
        fee_rows = conn.execute(
            "SELECT payment_status, COALESCE(SUM(amount), 0) AS total, COUNT(*) AS cnt "
            "FROM fees GROUP BY payment_status"
        ).fetchall()
        fee_summary = {
            "Paid": {"total": 0.0, "count": 0},
            "Pending": {"total": 0.0, "count": 0},
            "Partial": {"total": 0.0, "count": 0},
        }
        for row in fee_rows:
            if row["payment_status"] in fee_summary:
                fee_summary[row["payment_status"]] = {
                    "total": round(float(row["total"]), 2),
                    "count": row["cnt"],
                }
        total_fees = sum(v["total"] for v in fee_summary.values())
        collected_rate = (
            round((fee_summary["Paid"]["total"] / total_fees) * 100, 1)
            if total_fees
            else 0
        )

        # Exam performance
        exam_avg_row = conn.execute(
            "SELECT AVG((marks_obtained * 100.0) / total_marks) AS avg_pct "
            "FROM examinations WHERE total_marks > 0"
        ).fetchone()
        avg_exam_pct = round(exam_avg_row["avg_pct"], 1) if exam_avg_row["avg_pct"] is not None else 0

        recent_exams = [
            dict(r)
            for r in conn.execute(
                """
                SELECT e.exam_id, s.name AS student_name, e.exam_name, e.subject,
                       e.marks_obtained, e.total_marks, e.exam_date
                FROM examinations e
                LEFT JOIN students s ON e.student_id = s.student_id
                ORDER BY e.exam_date DESC, e.exam_id DESC
                LIMIT 5
                """
            ).fetchall()
        ]

    return jsonify(
        {
            "counts": counts,
            "attendance": {
                "breakdown": att_stats,
                "total": total_att,
                "rate": att_rate,
            },
            "fees": {
                "breakdown": fee_summary,
                "total": round(total_fees, 2),
                "collected_rate": collected_rate,
            },
            "examinations": {
                "average_pct": avg_exam_pct,
                "recent": recent_exams,
            },
        }
    )


@app.route("/api/students-list")
def students_list():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT student_id, name, roll_no, class, section "
            "FROM students ORDER BY name ASC"
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/records/<entity>", methods=["GET"])
def list_records(entity):
    if entity not in TABLES:
        return jsonify({"error": "Unknown table"}), 404
    keyword = request.args.get("q", "").strip()
    return jsonify({"records": fetch_records(entity, keyword)})


@app.route("/api/records/<entity>", methods=["POST"])
def create_record(entity):
    if is_read_only():
        return read_only_response()
    if entity not in TABLES:
        return jsonify({"error": "Unknown table"}), 404

    payload = request.get_json(silent=True) or {}
    values, error = validate_and_extract(entity, payload)
    if error:
        return jsonify({"error": error}), 400

    config = TABLES[entity]
    fields = list(values.keys())
    cols = ", ".join(f"`{f}`" for f in fields)
    placeholders = ", ".join("?" for _ in fields)
    sql = f"INSERT INTO `{config['table']}` ({cols}) VALUES ({placeholders})"

    try:
        with get_db() as conn:
            cursor = conn.execute(sql, [values[f] for f in fields])
            new_id = cursor.lastrowid
        return jsonify(
            {
                "message": f"{config['singular']} record added successfully!",
                "id": new_id,
            }
        ), 201
    except sqlite3.Error as err:
        return jsonify({"error": format_db_error(entity, err)}), 400


@app.route("/api/records/<entity>/<int:record_id>", methods=["PUT"])
def update_record(entity, record_id):
    if is_read_only():
        return read_only_response()
    if entity not in TABLES:
        return jsonify({"error": "Unknown table"}), 404

    payload = request.get_json(silent=True) or {}
    values, error = validate_and_extract(entity, payload)
    if error:
        return jsonify({"error": error}), 400

    config = TABLES[entity]
    fields = list(values.keys())
    assignments = ", ".join(f"`{f}` = ?" for f in fields)
    sql = f"UPDATE `{config['table']}` SET {assignments} WHERE `{config['pk']}` = ?"

    try:
        with get_db() as conn:
            cursor = conn.execute(sql, [values[f] for f in fields] + [record_id])
            if cursor.rowcount == 0:
                return jsonify({"error": "Record not found."}), 404
        return jsonify({"message": f"{config['singular']} record updated successfully!"})
    except sqlite3.Error as err:
        return jsonify({"error": format_db_error(entity, err)}), 400


@app.route("/api/records/<entity>/<int:record_id>", methods=["DELETE"])
def delete_record(entity, record_id):
    if is_read_only():
        return read_only_response()
    if entity not in TABLES:
        return jsonify({"error": "Unknown table"}), 404

    config = TABLES[entity]
    try:
        with get_db() as conn:
            cursor = conn.execute(
                f"DELETE FROM `{config['table']}` WHERE `{config['pk']}` = ?",
                (record_id,),
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Record not found."}), 404
        return jsonify({"message": f"{config['singular']} record deleted successfully!"})
    except sqlite3.Error as err:
        return jsonify({"error": format_db_error(entity, err)}), 400


@app.route("/api/export/<entity>")
def export_csv(entity):
    if entity not in TABLES:
        return jsonify({"error": "Unknown table"}), 404

    config = TABLES[entity]
    records = fetch_records(entity)
    columns = [config["pk"]] + [f["name"] for f in config["fields"]]
    if config["has_student_join"]:
        columns.append("student_name")

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{entity}.csv"'
        },
    )


@app.route("/api/reset-demo", methods=["POST"])
def api_reset_demo():
    if is_read_only():
        return read_only_response()
    try:
        reset_demo_data()
        return jsonify({"message": "Sample demo data restored!"})
    except sqlite3.Error as err:
        return jsonify({"error": str(err)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)

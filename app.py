from flask import Flask, jsonify, request, render_template

from database import get_db_connection, init_db
from models import Complaint

app = Flask(__name__)

init_db()

@app.route("/")
def index():
    return render_template("index.html")

def error_response(message, status_code):
    return jsonify({
        "success": False,
        "message": message
    }), status_code


# 1. Menampilkan seluruh pengaduan
@app.route("/api/complaints", methods=["GET"])
def get_complaints():
    connection = get_db_connection()

    try:
        rows = connection.execute(
            "SELECT * FROM complaints ORDER BY id DESC"
        ).fetchall()

        complaints = [
            Complaint.from_row(row).to_dict()
            for row in rows
        ]

        return jsonify({
            "success": True,
            "data": complaints
        }), 200

    finally:
        connection.close()


# 2. Menambahkan pengaduan
@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Format JSON tidak valid.", 400)

    required_fields = [
        "reporter",
        "title",
        "category",
        "location",
        "description",
        "severity"
    ]

    values = {
        field: str(data.get(field) or "").strip()
        for field in required_fields
    }

    if any(not value for value in values.values()):
        return error_response(
            "Semua field wajib diisi.",
            400
        )

    allowed_severities = ["Ringan", "Sedang", "Berat"]

    if values["severity"] not in allowed_severities:
        return error_response(
            "Tingkat kerusakan tidak valid.",
            400
        )

    complaint = Complaint(
        reporter=values["reporter"],
        title=values["title"],
        category=values["category"],
        location=values["location"],
        description=values["description"],
        severity=values["severity"],
        priority=Complaint.calculate_priority(
            values["severity"]
        )
    )

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO complaints (
                reporter,
                title,
                category,
                location,
                description,
                severity,
                priority
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            values["reporter"],
            values["title"],
            values["category"],
            values["location"],
            values["description"],
            values["severity"],
            complaint.calculate_priority(
                values["severity"]
            )
        ))

        connection.commit()

        complaint_id = cursor.lastrowid

        row = connection.execute(
            "SELECT * FROM complaints WHERE id = ?",
            (complaint_id,)
        ).fetchone()

        return jsonify({
            "success": True,
            "message": "Pengaduan berhasil ditambahkan.",
            "data": Complaint.from_row(row).to_dict()
        }), 201

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# 3. Menampilkan detail pengaduan
@app.route("/api/complaints/<int:complaint_id>", methods=["GET"])
def get_complaint(complaint_id):
    connection = get_db_connection()

    try:
        row = connection.execute(
            "SELECT * FROM complaints WHERE id = ?",
            (complaint_id,)
        ).fetchone()

        if row is None:
            return error_response(
                "Pengaduan tidak ditemukan.",
                404
            )

        return jsonify({
            "success": True,
            "data": Complaint.from_row(row).to_dict()
        }), 200

    finally:
        connection.close()


# 4. Memperbarui status pengaduan
@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["PUT"]
)
def update_complaint(complaint_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response("Format JSON tidak valid.", 400)

    status = str(data.get("status") or "").strip()

    allowed_statuses = [
        "Menunggu",
        "Diproses",
        "Selesai"
    ]

    if status not in allowed_statuses:
        return error_response(
            "Status pengaduan tidak valid.",
            400
        )

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            UPDATE complaints
            SET status = ?
            WHERE id = ?
        """, (status, complaint_id))

        if cursor.rowcount == 0:
            return error_response(
                "Pengaduan tidak ditemukan.",
                404
            )

        connection.commit()

        row = connection.execute(
            "SELECT * FROM complaints WHERE id = ?",
            (complaint_id,)
        ).fetchone()

        return jsonify({
            "success": True,
            "message": "Status berhasil diperbarui.",
            "data": Complaint.from_row(row).to_dict()
        }), 200

    finally:
        connection.close()


# 5. Menghapus pengaduan
@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["DELETE"]
)
def delete_complaint(complaint_id):
    connection = get_db_connection()

    try:
        cursor = connection.execute(
            "DELETE FROM complaints WHERE id = ?",
            (complaint_id,)
        )

        if cursor.rowcount == 0:
            return error_response(
                "Pengaduan tidak ditemukan.",
                404
            )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Pengaduan berhasil dihapus."
        }), 200

    finally:
        connection.close()


# Penanganan halaman atau endpoint yang tidak ditemukan
@app.errorhandler(404)
def not_found(error):
    return error_response("Endpoint tidak ditemukan.", 404)


# Penanganan kesalahan server
@app.errorhandler(500)
def internal_error(error):
    return error_response(
        "Terjadi kesalahan pada server.",
        500
    )


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
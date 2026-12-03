import os
import sqlite3
from functools import wraps

from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    session
)

from database import get_db_connection, init_db
from models import Complaint, User


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "development-secret-key-change-this"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)

init_db()



# HELPER


def error_response(message, status_code):
    return jsonify({
        "success": False,
        "message": message
    }), status_code


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return error_response(
                "Silakan login terlebih dahulu.",
                401
            )

        return function(*args, **kwargs)

    return wrapper


def role_required(required_role):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return error_response(
                    "Silakan login terlebih dahulu.",
                    401
                )

            if session.get("role") != required_role:
                return error_response(
                    "Anda tidak memiliki hak akses.",
                    403
                )

            return function(*args, **kwargs)

        return wrapper

    return decorator



# HALAMAN UTAMA

@app.route("/")
def index():
    return render_template("index.html")


# REGISTRASI

@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Format JSON tidak valid.",
            400
        )

    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")

    if not name or not email or not password:
        return error_response(
            "Nama, email, dan password wajib diisi.",
            400
        )

    if len(name) > 100:
        return error_response(
            "Nama maksimal 100 karakter.",
            400
        )

    if len(email) > 254 or "@" not in email:
        return error_response(
            "Format email tidak valid.",
            400
        )

    if len(password) < 8:
        return error_response(
            "Password minimal 8 karakter.",
            400
        )

    if len(password) > 128:
        return error_response(
            "Password maksimal 128 karakter.",
            400
        )

    password_hash = User.hash_password(password)

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO users (
                name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, 'mahasiswa')
        """, (
            name,
            email,
            password_hash
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Registrasi berhasil.",
            "data": {
                "id": cursor.lastrowid,
                "name": name,
                "email": email,
                "role": "mahasiswa"
            }
        }), 201

    except sqlite3.IntegrityError:
        connection.rollback()

        return error_response(
            "Email sudah terdaftar.",
            409
        )

    finally:
        connection.close()


# LOGIN

@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Format JSON tidak valid.",
            400
        )

    email = str(data.get("email") or "").strip().lower()
    password = str(data.get("password") or "")

    if not email or not password:
        return error_response(
            "Email dan password wajib diisi.",
            400
        )

    connection = get_db_connection()

    try:
        row = connection.execute("""
            SELECT * FROM users
            WHERE email = ?
        """, (email,)).fetchone()

        if row is None:
            return error_response(
                "Email atau password salah.",
                401
            )

        user = User.from_row(row)

        if not user.verify_password(password):
            return error_response(
                "Email atau password salah.",
                401
            )

        session.clear()

        session["user_id"] = user.id
        session["name"] = user.name
        session["role"] = user.role

        return jsonify({
            "success": True,
            "message": "Login berhasil.",
            "data": user.to_dict()
        }), 200

    finally:
        connection.close()


# LOGOUT

@app.route("/api/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    return jsonify({
        "success": True,
        "message": "Logout berhasil."
    }), 200


# INFORMASI PENGGUNA

@app.route("/api/me", methods=["GET"])
@login_required
def get_current_user():

    return jsonify({
        "success": True,
        "data": {
            "id": session["user_id"],
            "name": session["name"],
            "role": session["role"]
        }
    }), 200


# MENAMPILKAN PENGADUAN

@app.route("/api/complaints", methods=["GET"])
@login_required
def get_complaints():

    connection = get_db_connection()

    try:

        if session["role"] == "admin":

            rows = connection.execute("""
                SELECT * FROM complaints
                ORDER BY id DESC
            """).fetchall()

        else:

            rows = connection.execute("""
                SELECT * FROM complaints
                WHERE user_id = ?
                ORDER BY id DESC
            """, (session["user_id"],)).fetchall()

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


# MENAMBAHKAN PENGADUAN

@app.route("/api/complaints", methods=["POST"])
@login_required
def create_complaint():
    if session.get("role") != "mahasiswa":
            return error_response(
            "Hanya mahasiswa yang dapat membuat pengaduan.",
                403
            )
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Format JSON tidak valid.",
            400
        )

    required_fields = [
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

    allowed_severities = [
        "Ringan",
        "Sedang",
        "Berat"
    ]

    if values["severity"] not in allowed_severities:
        return error_response(
            "Tingkat kerusakan tidak valid.",
            400
        )

    priority = Complaint.calculate_priority(
        values["severity"]
    )

    connection = get_db_connection()

    try:

        cursor = connection.execute("""
            INSERT INTO complaints (
                user_id,
                reporter,
                title,
                category,
                location,
                description,
                severity,
                priority
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            session["name"],
            values["title"],
            values["category"],
            values["location"],
            values["description"],
            values["severity"],
            priority
        ))

        connection.commit()

        row = connection.execute("""
            SELECT * FROM complaints
            WHERE id = ?
        """, (cursor.lastrowid,)).fetchone()

        return jsonify({
            "success": True,
            "message": "Pengaduan berhasil ditambahkan.",
            "data": Complaint.from_row(row).to_dict()
        }), 201

    finally:
        connection.close()


# DETAIL PENGADUAN

@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["GET"]
)
@login_required
def get_complaint(complaint_id):

    connection = get_db_connection()

    try:

        row = connection.execute("""
            SELECT * FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

        if row is None:
            return error_response(
                "Pengaduan tidak ditemukan.",
                404
            )

        if (
            session["role"] != "admin"
            and row["user_id"] != session["user_id"]
        ):
            return error_response(
                "Anda tidak memiliki akses ke pengaduan ini.",
                403
            )

        return jsonify({
            "success": True,
            "data": Complaint.from_row(row).to_dict()
        }), 200

    finally:
        connection.close()


# MEMPERBARUI STATUS

@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["PUT"]
)
@role_required("admin")
def update_complaint(complaint_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return error_response(
            "Format JSON tidak valid.",
            400
        )

    status = str(data.get("status") or "").strip()

    allowed_statuses = [
        "Diverifikasi",
        "Ditolak",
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

        row = connection.execute("""
            SELECT * FROM complaints
            WHERE id = ?
        """, (complaint_id,)).fetchone()

        return jsonify({
            "success": True,
            "message": "Status berhasil diperbarui.",
            "data": Complaint.from_row(row).to_dict()
        }), 200

    finally:
        connection.close()


# MENGHAPUS PENGADUAN

@app.route(
    "/api/complaints/<int:complaint_id>",
    methods=["DELETE"]
)
@login_required
def delete_complaint(complaint_id):

    if session.get("role") != "mahasiswa":
        return error_response(
            "Hanya mahasiswa yang dapat menghapus pengaduan.",
            403
        )

    connection = get_db_connection()

    try:
        cursor = connection.execute("""
            DELETE FROM complaints
            WHERE id = ? AND user_id = ?
        """, (
            complaint_id,
            session["user_id"]
        ))

        if cursor.rowcount == 0:
            return error_response(
                "Pengaduan tidak ditemukan atau bukan milik Anda.",
                404
            )

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Pengaduan berhasil dihapus."
        }), 200

    finally:
        connection.close()
# ERROR HANDLING

@app.errorhandler(404)
def not_found(error):

    return error_response(
        "Endpoint tidak ditemukan.",
        404
    )


@app.errorhandler(500)
def internal_error(error):

    return error_response(
        "Terjadi kesalahan pada server.",
        500
    )



# MENJALANKAN APLIKASI

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
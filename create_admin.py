import sqlite3
from getpass import getpass

from database import get_db_connection, init_db
from models import User


def create_admin():
    init_db()

    print("=== PEMBUATAN AKUN ADMIN ===")

    name = input("Nama admin: ").strip()
    email = input("Email admin: ").strip().lower()
    password = getpass("Password: ")
    confirm_password = getpass("Konfirmasi password: ")

    if not name or not email or not password:
        print("Semua field wajib diisi.")
        return

    if len(password) < 8:
        print("Password minimal 8 karakter.")
        return

    if password != confirm_password:
        print("Konfirmasi password tidak cocok.")
        return

    password_hash = User.hash_password(password)

    connection = get_db_connection()

    try:
        connection.execute("""
            INSERT INTO users (
                name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, 'admin')
        """, (name, email, password_hash))

        connection.commit()

        print("\nAkun admin berhasil dibuat.")

    except sqlite3.IntegrityError:
        connection.rollback()
        print("\nEmail sudah terdaftar.")

    finally:
        connection.close()


if __name__ == "__main__":
    create_admin()
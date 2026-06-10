import pymysql
import pymysql.cursors
import os

def get_conn():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASS", ""),
        db=os.environ.get("DB_NAME", "db_ascon"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

def save_file_record(user_id, original_name, stored_path, nonce_hex):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO files (user_id, original_name, stored_path, nonce) VALUES (%s,%s,%s,%s)",
                (user_id, original_name, stored_path, nonce_hex)
            )
        conn.commit()

def get_file_record(file_id, user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM files WHERE id=%s AND user_id=%s", (file_id, user_id))
            return cur.fetchone()

def get_user_files(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM files WHERE user_id=%s ORDER BY created_at DESC",
                (user_id,)
            )
            return cur.fetchall()

def delete_file_record(file_id, user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM files WHERE id=%s AND user_id=%s", (file_id, user_id))
        conn.commit()

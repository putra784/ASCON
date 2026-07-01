import pymysql
import pymysql.cursors
import os
import secrets
from config import SHARE_EXPIRY_MINUTES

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

def is_user_admin(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT is_admin FROM users WHERE id=%s", (user_id,))
            row = cur.fetchone()
            return bool(row and row["is_admin"])
        
def get_admin_overview():
    """
    Ringkasan untuk dashboard admin: daftar user + jumlah file & total ukuran
    ciphertext masing-masing. TIDAK mengambil stored_path atau isi file apa pun,
    hanya metadata agregat.
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    u.id AS user_id,
                    u.username,
                    u.is_admin,
                    COUNT(f.id) AS file_count,
                    MAX(f.created_at) AS last_upload
                FROM users u
                LEFT JOIN files f ON f.user_id = u.id
                GROUP BY u.id, u.username, u.is_admin
                ORDER BY file_count DESC, u.username ASC
            """)
            return cur.fetchall()

def get_admin_totals():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total_users FROM users")
            total_users = cur.fetchone()["total_users"]
            cur.execute("SELECT COUNT(*) AS total_files FROM files")
            total_files = cur.fetchone()["total_files"]
            return {"total_users": total_users, "total_files": total_files}
        
        import secrets

def create_or_get_share(file_id, user_id):
    """Membuat share token baru, atau pakai yang sudah aktif kalau ada."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT token FROM file_shares WHERE file_id=%s AND created_by=%s AND is_active=1 AND created_at > (NOW() - INTERVAL %s MINUTE)",
                (file_id, user_id, SHARE_EXPIRY_MINUTES)
            )
            existing = cur.fetchone()
            if existing:
                return existing["token"]

            token = secrets.token_hex(16)
            cur.execute(
                "INSERT INTO file_shares (file_id, token, created_by) VALUES (%s,%s,%s)",
                (file_id, token, user_id)
            )
        conn.commit()
    return token


def get_share_by_token(token):
    """Ambil detail file dari share token. Tidak expose stored_path ke luar fungsi ini."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT fs.token, fs.created_at AS shared_at,
                       f.id AS file_id, f.original_name, f.stored_path,
                       f.created_at AS file_created_at,
                       u.username AS owner_username
                FROM file_shares fs
                JOIN files f ON f.id = fs.file_id
                JOIN users u ON u.id = f.user_id
                WHERE fs.token=%s AND fs.is_active=1 AND fs.created_at > (NOW() - INTERVAL %s MINUTE)
            """, (token, SHARE_EXPIRY_MINUTES))
            return cur.fetchone()


def revoke_share(file_id, user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE file_shares SET is_active=0 WHERE file_id=%s AND created_by=%s",
                (file_id, user_id)
            )
        conn.commit()
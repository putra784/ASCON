from flask import Blueprint, request, session, redirect, url_for, render_template, flash
import bcrypt
from models import get_conn, is_user_admin
from models import get_conn

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("files.dashboard"))
    return render_template("index.html")

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("files.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id, password FROM users WHERE username=%s", (username,))
                user = cur.fetchone()
        if user and bcrypt.checkpw(
            password.encode(),
            user["password"].encode()
        ):
            session["user_id"] = user["id"]
            session["username"] = username
            session["is_admin"] = is_user_admin(user["id"])
            return redirect(url_for("files.dashboard"))
        flash("Username atau kata sandi salah.", "error")
    return render_template("auth.html", mode="login")

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("files.dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")
        if password != confirm:
            flash("Kata sandi tidak cocok.", "error")
            return render_template("auth.html", mode="register")
        if len(password) < 8:
            flash("Kata sandi minimal 8 karakter.", "error")
            return render_template("auth.html", mode="register")
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)",
                                (username, hashed))
                conn.commit()
            flash("Akun berhasil dibuat. Silakan masuk.", "success")
            return redirect(url_for("auth.login"))
        except Exception as e:
            print("REGISTER ERROR:", e)
            flash(f"Error: {e}", "error")
    return render_template("auth.html", mode="register")

@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))

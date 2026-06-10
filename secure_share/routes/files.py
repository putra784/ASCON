import os
import uuid
import io

from flask import (
    Blueprint,
    request,
    session,
    send_file,
    abort,
    jsonify,
    redirect,
    url_for,
    render_template,
    flash
)

from config import ASCON_KEY, UPLOAD_FOLDER
from crypto import encrypt_file, decrypt_file
from models import (
    save_file_record,
    get_file_record,
    get_user_files,
    delete_file_record
)

files_bp = Blueprint("files", __name__)

def _assoc(user_id, original_name):
    return f"{user_id}:{original_name}".encode()

def _login_required():
    return "user_id" not in session

@files_bp.route("/dashboard")
def dashboard():
    if _login_required():
        return redirect(url_for("auth.login"))
    files = get_user_files(session["user_id"])
    return render_template("dashboard.html", files=files)

@files_bp.route("/upload", methods=["POST"])
def upload():
    if _login_required():
        return jsonify({"error": "Unauthorized"}), 401
    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "Tidak ada file dipilih"}), 400

    plaintext     = file.read()
    original_name = file.filename
    user_id       = session["user_id"]

    ciphertext, nonce = encrypt_file(plaintext, ASCON_KEY, _assoc(user_id, original_name))

    stored_filename = f"{uuid.uuid4().hex}.enc"
    stored_path     = os.path.join(UPLOAD_FOLDER, stored_filename)
    with open(stored_path, "wb") as f:
        f.write(ciphertext)

    save_file_record(
        user_id=user_id,
        original_name=original_name,
        stored_path=stored_path,
        nonce_hex=nonce.hex()
    )
    return jsonify({"message": "Upload berhasil"}), 201

@files_bp.route("/download/<int:file_id>")
def download(file_id):
    if _login_required():
        return redirect(url_for("auth.login"))
    record = get_file_record(file_id, session["user_id"])
    if not record:
        abort(404)

    with open(record["stored_path"], "rb") as f:
        ciphertext = f.read()

    try:
        plaintext = decrypt_file(
            ciphertext,
            ASCON_KEY,
            bytes.fromhex(record["nonce"]),
            _assoc(session["user_id"], record["original_name"])
        )
    except ValueError:
        flash("Gagal mendekripsi file. Integritas file tidak valid.", "error")
        return redirect(url_for("files.dashboard"))

    return send_file(
        io.BytesIO(plaintext),
        download_name=record["original_name"],
        as_attachment=True
    )

@files_bp.route("/delete/<int:file_id>", methods=["POST"])
def delete(file_id):
    if _login_required():
        return redirect(url_for("auth.login"))
    record = get_file_record(file_id, session["user_id"])
    if not record:
        abort(404)
    try:
        os.remove(record["stored_path"])
    except FileNotFoundError:
        pass
    delete_file_record(file_id, session["user_id"])
    flash("File berhasil dihapus.", "success")
    return redirect(url_for("files.dashboard"))

import os
import uuid
import io
import time
from datetime import datetime

from models import (
    save_file_record,
    get_file_record,
    get_user_files,
    delete_file_record,
    create_or_get_share,
    get_share_by_token,
    revoke_share
)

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

from config import UPLOAD_FOLDER
from crypto import (
    encrypt_file,
    decrypt_file,
    generate_key,
    pack_enc_file,
    unpack_enc_file,
    ALGORITHM
)
from models import (
    save_file_record,
    get_file_record,
    get_user_files,
    delete_file_record
)

files_bp = Blueprint("files", __name__)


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
    """
    Revisi 1-4: Upload = proses ENCRYPT.
    - Hanya file hasil enkripsi (.enc) yang disimpan di server & DB.
    - Key dibuat acak per file dan TIDAK PERNAH disimpan di backend/DB.
    - Key hanya dikembalikan satu kali lewat response ini, untuk ditampilkan
      ke user di halaman /encrypt/result.
    """
    if _login_required():
        return jsonify({"error": "Unauthorized"}), 401
    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "Tidak ada file dipilih"}), 400

    plaintext     = file.read()
    original_name = file.filename
    user_id       = session["user_id"]

    key = generate_key()
    t_start = time.perf_counter()
    ciphertext, nonce = encrypt_file(plaintext, key, original_name.encode("utf-8"))
    t_end = time.perf_counter()
    print(f"[DEBUG] Enkripsi '{original_name}' ({len(plaintext)} bytes) selesai dalam {t_end - t_start:.6f} detik")
    enc_blob = pack_enc_file(original_name, nonce, ciphertext)

    stored_filename = f"{uuid.uuid4().hex}.enc"
    stored_path     = os.path.join(UPLOAD_FOLDER, stored_filename)
    with open(stored_path, "wb") as f:
        f.write(enc_blob)

    save_file_record(
        user_id=user_id,
        original_name=original_name,
        stored_path=stored_path,
        nonce_hex=nonce.hex()
    )

    return jsonify({
        "message": "File berhasil dienkripsi",
        "original_name": original_name,
        "encrypted_name": stored_filename,
        "algorithm": ALGORITHM,
        "nonce": nonce.hex(),
        "key": key.hex(),
        "size": len(enc_blob),
        "timestamp": datetime.now().strftime("%d %b %Y, %H:%M:%S")
    }), 201


@files_bp.route("/download/<int:file_id>")
def download(file_id):
    """Revisi 2: download mengirim file .enc apa adanya, TANPA proses decrypt."""
    if _login_required():
        return redirect(url_for("auth.login"))
    record = get_file_record(file_id, session["user_id"])
    if not record:
        abort(404)

    return send_file(
        record["stored_path"],
        download_name=f"{record['original_name']}.enc",
        as_attachment=True
    )


@files_bp.route("/encrypt/result")
def encrypt_result():
    """
    Revisi 4: halaman hasil enkripsi (nama file, algoritma, nonce, key, ukuran, waktu).
    Data diambil dari sessionStorage di browser (lihat script di dashboard.html),
    sehingga key tidak pernah singgah di server/DB.
    """
    if _login_required():
        return redirect(url_for("auth.login"))
    return render_template("encrypt_result.html")


@files_bp.route("/decrypt", methods=["GET", "POST"])
def decrypt():
    """Revisi 3, 5, 6, 7: proses decrypt terpisah, wajib pakai key dari user."""
    if _login_required():
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        enc_file = request.files.get("encfile")
        key_hex  = request.form.get("key", "").strip()

        if not enc_file or enc_file.filename == "":
            flash("Pilih file .enc terlebih dahulu.", "error")
            return render_template("decrypt.html")

        if not key_hex:
            flash("Masukkan key untuk mendekripsi file.", "error")
            return render_template("decrypt.html")

        try:
            key = bytes.fromhex(key_hex)
        except ValueError:
            flash("Format key tidak valid. Key harus berupa hex string.", "error")
            return render_template("decrypt.html")

        try:
            data = enc_file.read()
            original_name, nonce, ciphertext = unpack_enc_file(data)
            t_start = time.perf_counter()
            plaintext = decrypt_file(ciphertext, key, nonce, original_name.encode("utf-8"))
            t_end = time.perf_counter()
            print(f"[DEBUG] Dekripsi '{original_name}' ({len(ciphertext)} bytes) selesai dalam {t_end - t_start:.6f} detik")
        except ValueError:
            print(f"[DEBUG] Dekripsi GAGAL (key salah / file dimanipulasi)")
            flash("Key tidak valid atau file telah dimodifikasi.", "error")
            return render_template("decrypt.html")

        return send_file(
            io.BytesIO(plaintext),
            download_name=original_name,
            as_attachment=True
        )

    return render_template("decrypt.html")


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

@files_bp.route("/share/<int:file_id>", methods=["POST"])
def share(file_id):
    """
    Membuat link share untuk file milik user yang sedang login.
    Yang dibagikan hanya AKSES ke file terenkripsi (.enc) — key tetap
    harus diberikan terpisah oleh pemilik, sistem tidak pernah menyimpannya.
    """
    if _login_required():
        return jsonify({"error": "Unauthorized"}), 401
    record = get_file_record(file_id, session["user_id"])
    if not record:
        abort(404)

    token = create_or_get_share(file_id, session["user_id"])
    share_url = url_for("files.shared_view", token=token, _external=True)
    return jsonify({"share_url": share_url}), 200


@files_bp.route("/unshare/<int:file_id>", methods=["POST"])
def unshare(file_id):
    """Menonaktifkan link share yang sudah dibuat sebelumnya."""
    if _login_required():
        return jsonify({"error": "Unauthorized"}), 401
    record = get_file_record(file_id, session["user_id"])
    if not record:
        abort(404)
    revoke_share(file_id, session["user_id"])
    return jsonify({"message": "Share dinonaktifkan"}), 200


@files_bp.route("/shared/<token>")
def shared_view(token):
    """Halaman yang dilihat penerima link share (harus login)."""
    if _login_required():
        return redirect(url_for("auth.login"))
    share = get_share_by_token(token)
    if not share:
        abort(404)
    return render_template("shared_view.html", share=share)


@files_bp.route("/shared/<token>/download")
def shared_download(token):
    """Download file .enc lewat link share. Tetap TIDAK didekripsi di sini."""
    if _login_required():
        return redirect(url_for("auth.login"))
    share = get_share_by_token(token)
    if not share:
        abort(404)
    return send_file(
        share["stored_path"],
        download_name=f"{share['original_name']}.enc",
        as_attachment=True
    )
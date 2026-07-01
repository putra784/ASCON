from flask import Flask
from config import SECRET_KEY, UPLOAD_FOLDER
from routes.auth import auth_bp
from routes.files import files_bp
from routes.admin import admin_bp
import os

app = Flask(__name__)

app.secret_key = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.register_blueprint(auth_bp)
app.register_blueprint(files_bp)
app.register_blueprint(admin_bp)


if __name__ == "__main__":
    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )
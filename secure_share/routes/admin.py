from flask import Blueprint, session, redirect, url_for, render_template, abort
from models import is_user_admin, get_admin_overview, get_admin_totals

admin_bp = Blueprint("admin", __name__)


def _admin_required():
    if "user_id" not in session:
        return False
    return is_user_admin(session["user_id"])


@admin_bp.route("/admin")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    if not _admin_required():
        abort(403)

    overview = get_admin_overview()
    totals = get_admin_totals()
    return render_template("admin_dashboard.html", overview=overview, totals=totals)
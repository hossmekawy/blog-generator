import json
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from extensions import db
from models import Account
from config import Config

bp = Blueprint("schedule", __name__, url_prefix="/schedule")

DAYS_OF_WEEK = [
    ("mon", "Mon"), ("tue", "Tue"), ("wed", "Wed"),
    ("thu", "Thu"), ("fri", "Fri"), ("sat", "Sat"), ("sun", "Sun"),
]


@bp.route("/")
def index():
    accounts = Account.query.order_by(Account.name).all()
    next_runs = {}
    try:
        from scheduler import get_next_run_time
        for acc in accounts:
            next_runs[acc.id] = get_next_run_time(acc.id)
    except Exception:
        pass

    return render_template("schedule.html",
                           accounts=accounts,
                           schedule_types=Config.SCHEDULE_TYPES,
                           days_of_week=DAYS_OF_WEEK,
                           next_runs=next_runs)


@bp.route("/<int:account_id>", methods=["POST"])
def update(account_id):
    account = Account.query.get_or_404(account_id)
    stype = request.form.get("schedule_type", "disabled")

    config: dict = {"type": stype}

    if stype in ("every_15m", "every_30m", "every_1h", "every_2h", "every_3h",
                 "every_4h", "every_6h", "every_8h", "every_12h"):
        pass  # no extra fields needed

    elif stype == "interval":
        config["value"] = int(request.form.get("interval_value", 1))
        config["unit"]  = request.form.get("interval_unit", "hours")

    elif stype == "daily":
        raw_times = request.form.getlist("daily_times")
        times = [t.strip() for t in raw_times if t.strip()]
        config["times"] = times or ["08:00"]

    elif stype in ("weekdays", "weekends"):
        config["time"] = request.form.get("simple_time", "08:00")

    elif stype == "weekly":
        config["days"] = request.form.getlist("weekly_days") or ["sun"]
        config["time"] = request.form.get("weekly_time", "08:00")

    elif stype == "monthly":
        config["day"]  = int(request.form.get("monthly_day", 1))
        config["time"] = request.form.get("monthly_time", "08:00")

    elif stype == "custom":
        config["cron"] = request.form.get("cron_expr", "0 8 * * *").strip()

    account.schedule_dict = config
    db.session.commit()

    try:
        from scheduler import schedule_account
        schedule_account(account)
        flash(f"Schedule updated for '{account.name}'.", "success")
    except Exception as exc:
        flash(f"Saved but scheduler error: {exc}", "warning")

    return redirect(url_for("schedule.index"))


@bp.route("/api/next-run/<int:account_id>")
def next_run_api(account_id):
    try:
        from scheduler import get_next_run_time
        return jsonify({"next_run": get_next_run_time(account_id)})
    except Exception as exc:
        return jsonify({"next_run": None, "error": str(exc)})

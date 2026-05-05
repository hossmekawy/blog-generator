from flask import Blueprint, render_template, request, jsonify
from models import Log, Account, BlogPost

bp = Blueprint("logs", __name__, url_prefix="/logs")


@bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    per_page = 50
    status_filter = request.args.get("status", "")
    action_filter = request.args.get("action", "")
    account_filter = request.args.get("account_id", "", type=str)

    query = Log.query

    if status_filter:
        query = query.filter(Log.status == status_filter)
    if action_filter:
        query = query.filter(Log.action == action_filter)
    if account_filter.isdigit():
        query = query.filter(Log.account_id == int(account_filter))

    logs = query.order_by(Log.timestamp.desc()).paginate(page=page, per_page=per_page, error_out=False)
    accounts = Account.query.order_by(Account.name).all()

    return render_template("logs.html", logs=logs, accounts=accounts,
                           status_filter=status_filter,
                           action_filter=action_filter,
                           account_filter=account_filter)


@bp.route("/api")
def api():
    """Return recent logs as JSON for live dashboard updates."""
    limit = request.args.get("limit", 20, type=int)
    logs = Log.query.order_by(Log.timestamp.desc()).limit(limit).all()
    return jsonify([
        {
            "id": l.id,
            "account_id": l.account_id,
            "post_id": l.post_id,
            "action": l.action,
            "status": l.status,
            "message": l.message,
            "timestamp": l.timestamp.isoformat(),
        }
        for l in logs
    ])

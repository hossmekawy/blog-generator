from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from extensions import db
from models import Account
from config import Config

bp = Blueprint("accounts", __name__, url_prefix="/accounts")


def _save_account_from_form(account: Account):
    account.name         = request.form["name"]
    account.api_endpoint = request.form.get("api_endpoint", "")
    account.api_token    = request.form.get("api_token", "")
    account.author_name  = request.form.get("author_name", "")
    account.author_role  = request.form.get("author_role", "")
    account.language     = request.form.get("language", "en")
    account.ai_provider  = request.form.get("ai_provider", "gemini")
    account.ai_model     = request.form.get("ai_model", "gemini-2.5-flash-lite")

    # Multi-select categories submitted as repeated field "categories"
    cats = request.form.getlist("categories")
    if not cats:
        cats = [request.form.get("category", "Technology")]  # fallback single
    account.category_list = cats


@bp.route("/")
def index():
    accounts = Account.query.order_by(Account.name).all()
    return render_template("accounts.html", accounts=accounts,
                           providers=Config.AI_PROVIDERS,
                           categories=Config.CONTENT_CATEGORIES)


@bp.route("/new", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        account = Account(name="")
        _save_account_from_form(account)
        db.session.add(account)
        db.session.commit()
        flash(f"Account '{account.name}' created.", "success")
        return redirect(url_for("accounts.index"))

    return render_template("account_form.html", account=None,
                           providers=Config.AI_PROVIDERS,
                           categories=Config.CONTENT_CATEGORIES,
                           languages=Config.LANGUAGES)


@bp.route("/<int:account_id>/edit", methods=["GET", "POST"])
def edit(account_id):
    account = Account.query.get_or_404(account_id)
    if request.method == "POST":
        _save_account_from_form(account)
        account.active = "active" in request.form
        db.session.commit()
        # Rebuild scheduler job
        try:
            from scheduler import schedule_account
            schedule_account(account)
        except Exception:
            pass
        flash(f"Account '{account.name}' updated.", "success")
        return redirect(url_for("accounts.index"))

    return render_template("account_form.html", account=account,
                           providers=Config.AI_PROVIDERS,
                           categories=Config.CONTENT_CATEGORIES,
                           languages=Config.LANGUAGES)


@bp.route("/<int:account_id>/delete", methods=["POST"])
def delete(account_id):
    account = Account.query.get_or_404(account_id)
    name = account.name
    try:
        from scheduler import remove_account_job
        remove_account_job(account_id)
    except Exception:
        pass
    db.session.delete(account)
    db.session.commit()
    flash(f"Account '{name}' deleted.", "warning")
    return redirect(url_for("accounts.index"))


@bp.route("/<int:account_id>/toggle", methods=["POST"])
def toggle(account_id):
    account = Account.query.get_or_404(account_id)
    account.active = not account.active
    db.session.commit()
    flash(f"Account '{account.name}' {'activated' if account.active else 'deactivated'}.", "info")
    return redirect(url_for("accounts.index"))


@bp.route("/<int:account_id>/test-connection", methods=["POST"])
def test_connection(account_id):
    account = Account.query.get_or_404(account_id)
    from services.publisher import Publisher
    ok, msg = Publisher().test_connection(account.api_endpoint or "", account.api_token or "")
    return jsonify({"success": ok, "message": msg})

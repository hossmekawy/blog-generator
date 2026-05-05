from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from extensions import db
from models import ApiKey
from config import Config

bp = Blueprint("api_keys", __name__, url_prefix="/api-keys")


@bp.route("/")
def index():
    keys_by_provider = {}
    for prov_id, prov_info in Config.AI_PROVIDERS.items():
        keys_by_provider[prov_id] = {
            "label": prov_info["label"],
            "models": prov_info["models"],
            "key_list": ApiKey.query.filter_by(provider=prov_id).order_by(ApiKey.created_at.desc()).all(),
        }
    return render_template("api_keys.html", keys_by_provider=keys_by_provider)


@bp.route("/add", methods=["POST"])
def add():
    provider = request.form.get("provider")
    key_value = request.form.get("key_value", "").strip()
    label = request.form.get("label", "").strip()

    if not provider or not key_value:
        flash("Provider and API key are required.", "error")
        return redirect(url_for("api_keys.index"))

    if provider not in Config.AI_PROVIDERS:
        flash("Invalid provider.", "error")
        return redirect(url_for("api_keys.index"))

    api_key = ApiKey(provider=provider, key_value=key_value, label=label)
    db.session.add(api_key)
    db.session.commit()
    flash(f"API key added for {Config.AI_PROVIDERS[provider]['label']}.", "success")
    return redirect(url_for("api_keys.index"))


@bp.route("/<int:key_id>/delete", methods=["POST"])
def delete(key_id):
    key = ApiKey.query.get_or_404(key_id)
    db.session.delete(key)
    db.session.commit()
    flash("API key deleted.", "warning")
    return redirect(url_for("api_keys.index"))


@bp.route("/<int:key_id>/toggle", methods=["POST"])
def toggle(key_id):
    key = ApiKey.query.get_or_404(key_id)
    key.is_active = not key.is_active
    db.session.commit()
    return jsonify({"active": key.is_active})


@bp.route("/<int:key_id>/reset-fails", methods=["POST"])
def reset_fails(key_id):
    from providers.key_manager import reset_key_fails
    reset_key_fails(key_id)
    flash("Fail count reset — key re-enabled.", "success")
    return redirect(url_for("api_keys.index"))


@bp.route("/<int:key_id>/test", methods=["POST"])
def test_key(key_id):
    key = ApiKey.query.get_or_404(key_id)
    try:
        from providers import get_provider
        from config import Config
        default_model = Config.AI_PROVIDERS[key.provider]["models"][0]
        provider = get_provider(key.provider)
        ok, msg = provider.test_key(key.key_value, default_model)
    except Exception as exc:
        ok, msg = False, str(exc)
    return jsonify({"success": ok, "message": msg})


@bp.route("/api/models/<provider>")
def get_models(provider):
    """Return available models for a provider — used by account form JS."""
    models = Config.AI_PROVIDERS.get(provider, {}).get("models", [])
    return jsonify(models)

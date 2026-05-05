from flask import Blueprint, render_template, request, flash, redirect, url_for
from models import Setting
from config import Config

bp = Blueprint("settings", __name__, url_prefix="/settings")

SETTINGS_SCHEMA = [
    {
        "key": "default_ai_provider",
        "label": "Default AI Provider",
        "type": "select",
        "options": list(Config.AI_PROVIDERS.keys()),
        "default": "gemini",
    },
    {
        "key": "trend_cache_ttl",
        "label": "Trend Cache TTL (seconds)",
        "type": "number",
        "default": "1800",
        "help": "How long scraped trends are cached before re-fetching.",
    },
    {
        "key": "max_key_fails",
        "label": "Max Key Fail Count",
        "type": "number",
        "default": "3",
        "help": "Keys that fail this many times are skipped automatically.",
    },
    {
        "key": "publish_retry_count",
        "label": "Publish Retry Attempts",
        "type": "number",
        "default": "3",
    },
    {
        "key": "words_min",
        "label": "Minimum Post Word Count",
        "type": "number",
        "default": "800",
    },
    {
        "key": "words_max",
        "label": "Maximum Post Word Count",
        "type": "number",
        "default": "1500",
    },
]


@bp.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        for field in SETTINGS_SCHEMA:
            value = request.form.get(field["key"], field.get("default", ""))
            Setting.set(field["key"], value)
        flash("Settings saved.", "success")
        return redirect(url_for("settings.index"))

    current = {f["key"]: Setting.get(f["key"], f.get("default", "")) for f in SETTINGS_SCHEMA}
    return render_template(
        "settings.html",
        schema=SETTINGS_SCHEMA,
        current=current,
        providers=Config.AI_PROVIDERS,
        unsplash_key=bool(Config.UNSPLASH_ACCESS_KEY),
        pexels_key=bool(Config.PEXELS_API_KEY),
        pixabay_key=bool(Config.PIXABAY_API_KEY),
    )

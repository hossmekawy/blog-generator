from flask import Blueprint, render_template, request, jsonify
from config import Config
from scrapers import get_all_trends
from scrapers import cache as trend_cache

bp = Blueprint("trends", __name__, url_prefix="/trends")


@bp.route("/")
def index():
    from models import Account
    category = request.args.get("category", Config.CONTENT_CATEGORIES[0])
    trends = get_all_trends(category, limit_per_source=10) if request.args.get("load") else []
    accounts = Account.query.filter_by(active=True).order_by(Account.name).all()
    return render_template("trends.html",
                           categories=Config.CONTENT_CATEGORIES,
                           selected_category=category,
                           trends=trends,
                           accounts=accounts)


@bp.route("/fetch")
def fetch():
    """AJAX endpoint — returns JSON list of trends for a category."""
    category = request.args.get("category", "Technology")
    force = request.args.get("force", "0") == "1"

    if force:
        trend_cache.invalidate(category=category)

    trends = get_all_trends(category, limit_per_source=10)
    return jsonify({"category": category, "trends": trends, "count": len(trends)})

from flask import Blueprint, render_template
from models import Account, BlogPost, Log
from extensions import db
from sqlalchemy import func

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    total_accounts = Account.query.count()
    active_accounts = Account.query.filter_by(active=True).count()
    total_posts = BlogPost.query.count()
    published_posts = BlogPost.query.filter_by(status="published").count()
    failed_posts = BlogPost.query.filter_by(status="failed").count()
    draft_posts = BlogPost.query.filter_by(status="draft").count()

    recent_posts = (
        BlogPost.query
        .order_by(BlogPost.created_at.desc())
        .limit(10)
        .all()
    )
    recent_logs = (
        Log.query
        .order_by(Log.timestamp.desc())
        .limit(15)
        .all()
    )
    accounts = Account.query.order_by(Account.name).all()

    return render_template(
        "dashboard.html",
        total_accounts=total_accounts,
        active_accounts=active_accounts,
        total_posts=total_posts,
        published_posts=published_posts,
        failed_posts=failed_posts,
        draft_posts=draft_posts,
        recent_posts=recent_posts,
        recent_logs=recent_logs,
        accounts=accounts,
    )

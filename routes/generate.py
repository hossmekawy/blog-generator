from flask import Blueprint, render_template, request, jsonify
from models import Account, BlogPost
from config import Config

bp = Blueprint("generate", __name__, url_prefix="/generate")


@bp.route("/")
def index():
    accounts = Account.query.filter_by(active=True).order_by(Account.name).all()
    return render_template("generate.html", accounts=accounts,
                           categories=Config.CONTENT_CATEGORIES)


@bp.route("/run", methods=["POST"])
def run():
    data = request.get_json(silent=True) or {}
    account_id     = data.get("account_id") or request.form.get("account_id")
    topic_override = (data.get("topic") or request.form.get("topic", "")).strip() or None
    do_publish     = data.get("publish", False)

    if not account_id:
        return jsonify({"success": False, "error": "account_id is required"}), 400

    account = Account.query.get(int(account_id))
    if not account:
        return jsonify({"success": False, "error": "Account not found"}), 404

    try:
        from services.blog_generator import BlogGenerator
        post = BlogGenerator().generate_for_account(account, topic_override=topic_override)

        if not post:
            return jsonify({"success": False, "error": "Generation failed — check Logs for details"})

        if do_publish:
            from services.publisher import Publisher
            Publisher().publish(post, account)

        return jsonify({
            "success": True,
            "post": {
                "id":       post.id,
                "title":    post.title,
                "category": post.category,
                "language": post.language,
                "read_time": post.read_time,
                "status":   post.status,
                "summary":  post.summary,
                "slug":     post.slug,
            },
        })
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@bp.route("/post/<int:post_id>")
def view_post(post_id):
    post = BlogPost.query.get_or_404(post_id)
    return render_template("post_detail.html", post=post)


@bp.route("/post/<int:post_id>/publish", methods=["POST"])
def publish_post(post_id):
    post    = BlogPost.query.get_or_404(post_id)
    account = Account.query.get(post.account_id)
    if not account:
        return jsonify({"success": False, "error": "Account not found"}), 404
    from services.publisher import Publisher
    ok = Publisher().publish(post, account)
    return jsonify({"success": ok, "status": post.status})

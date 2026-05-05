import logging
from flask import Flask
from config import Config
from extensions import db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    from routes import register_blueprints
    register_blueprints(app)

    with app.app_context():
        db.create_all()
        _migrate_db()

    return app


def _migrate_db():
    """Add new columns to existing tables without losing data."""
    from sqlalchemy import text

    migrations = [
        "ALTER TABLE accounts ADD COLUMN categories_json TEXT DEFAULT '[\"Technology\"]'",
        "ALTER TABLE accounts ADD COLUMN language VARCHAR(20) DEFAULT 'en'",
        "ALTER TABLE blog_posts ADD COLUMN language VARCHAR(20) DEFAULT 'en'",
    ]
    for sql in migrations:
        try:
            db.session.execute(text(sql))
            db.session.commit()
        except Exception:
            db.session.rollback()  # column already exists — ignore


def main():
    app = create_app()

    from scheduler import init_scheduler
    init_scheduler(app)

    app.run(debug=True, use_reloader=False, host="0.0.0.0", port=5000)


if __name__ == "__main__":
    main()

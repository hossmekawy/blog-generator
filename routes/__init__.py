from .dashboard import bp as dashboard_bp
from .accounts import bp as accounts_bp
from .api_keys import bp as api_keys_bp
from .trends import bp as trends_bp
from .generate import bp as generate_bp
from .schedule import bp as schedule_bp
from .logs import bp as logs_bp
from .settings import bp as settings_bp


def register_blueprints(app):
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(api_keys_bp)
    app.register_blueprint(trends_bp)
    app.register_blueprint(generate_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(settings_bp)

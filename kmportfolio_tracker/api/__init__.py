from flask import Flask

from kmportfolio_tracker.api import errors
from kmportfolio_tracker.api.routes import account, assets, portfolios


def create_app():
    app = Flask(__name__)
    app.register_blueprint(account.bp)
    app.register_blueprint(assets.bp)
    app.register_blueprint(portfolios.bp)
    errors.register_error_handlers(app)
    return app

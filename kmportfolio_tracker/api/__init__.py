from flask import Flask

from kmportfolio_tracker.api import errors
from kmportfolio_tracker.api.routes import account


#build flask app and connect parts
def create_app():
    app = Flask(__name__)
    app.register_blueprint(account.bp)
    errors.register_error_handlers(app)
    return app
from flask import Flask

from kmportfolio_tracker.api import errors


#build flask app and connect parts
def create_app():
    app = Flask(__name__)
    errors.register_error_handlers(app)
    return app
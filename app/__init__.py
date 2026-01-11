"""Flask application factory."""

import os
from flask import Flask
from .models import db


def create_app(config_class=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # Load config
    if config_class:
        app.config.from_object(config_class)
    else:
        from config import Config
        app.config.from_object(Config)

    # Initialize database
    db.init_app(app)

    # Create database tables
    with app.app_context():
        # Ensure data directory exists
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        db.create_all()

    # Register routes
    from . import routes
    app.register_blueprint(routes.bp)

    return app

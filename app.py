from flask import Flask
from flask_cors import CORS
from config import Config
from extensions import db, migrate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Enable CORS for frontend
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Import models so Alembic/Flask-Migrate can see them
    from models import person, village, round, contribution  # noqa: F401

    from routes import (
        health_bp,
        members_bp,
        villages_bp,
        contributions_bp,
        rounds_bp,
        reports_bp,
    )

    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(members_bp, url_prefix="/api")
    app.register_blueprint(villages_bp, url_prefix="/api")
    app.register_blueprint(contributions_bp, url_prefix="/api")
    app.register_blueprint(rounds_bp, url_prefix="/api")
    app.register_blueprint(reports_bp, url_prefix="/api")
    return app 

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)

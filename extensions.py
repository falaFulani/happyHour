from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Shared extension instances used across the app and models.
db = SQLAlchemy()
migrate = Migrate()



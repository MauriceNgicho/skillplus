"""Shared Flask extension instances.

Kept in their own module so models, services and schemas can import them
without importing the application factory (which would create a circular
import).
"""

from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
bcrypt = Bcrypt()
cors = CORS()

__all__ = ["bcrypt", "cors", "db", "jwt", "migrate"]

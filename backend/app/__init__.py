"""Flask application factory."""

from flask import Flask

from app.config import get_config, validate_required_config
from app.extensions import bcrypt, cors, db, jwt, migrate
from app.utils.errors import register_error_handlers


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    if config_name.lower() == "production":
        validate_required_config(app.config)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    bcrypt.init_app(app)
    cors.init_app(
        app,
        resources={
            r"/api/*": {"origins": app.config["CORS_ORIGINS"]},
            r"/uploads/*": {"origins": app.config["CORS_ORIGINS"]},
        },
    )

    register_error_handlers(app, jwt)

    @jwt.user_identity_loader
    def user_identity_lookup(user_id):
        """Store the subject as a string to satisfy JWT 'sub' requirements."""
        return str(user_id)

    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        """Load the user referenced by a JWT subject."""
        # Local import avoids circular imports during app initialization.
        from app.models.user import User

        try:
            user_id = int(jwt_data.get("sub"))
        except (TypeError, ValueError):
            return None
        return User.query.get(user_id)

    @jwt.token_in_blocklist_loader
    def token_is_revoked(_jwt_header, jwt_payload):
        """Reject tokens issued before the user's last logout."""
        # Local import avoids circular imports during app initialization.
        from app.models.user import User

        try:
            user_id = int(jwt_payload.get("sub"))
        except (TypeError, ValueError):
            return False

        user = User.query.get(user_id)
        if user is None:
            return False
        # Older tokens without the claim default to version 0.
        return jwt_payload.get("token_version", 0) != (user.token_version or 0)

    # Register API blueprints
    from app.routes.auth import bp as auth_bp
    from app.routes.courses import bp as courses_bp
    from app.routes.enrollments import bp as enrollments_bp
    from app.routes.lessons import bp as lessons_bp
    from app.routes.progress import bp as progress_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(courses_bp)
    app.register_blueprint(lessons_bp)
    app.register_blueprint(enrollments_bp)
    app.register_blueprint(progress_bp)

    # Import models so their tables are registered with SQLAlchemy/Migrate.
    with app.app_context():
        from app.models import (  # noqa: F401
            Company,
            Course,
            Enrollment,
            Lesson,
            LessonProgress,
            User,
        )

    return app

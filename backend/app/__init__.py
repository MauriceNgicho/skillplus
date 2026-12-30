"""Flask application factory."""

from flask import Flask, request

from app.config import get_config, validate_required_config
from app.extensions import bcrypt, cors, db, jwt, migrate
from app.utils.errors import register_error_handlers
from app.utils.responses import error_response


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

    @app.before_request
    def enforce_password_change():
        """Block normal API access for users who must change their password."""
        if not request.path.startswith("/api/"):
            return None

        # Public/auth endpoints that must remain reachable.
        allowed = {
            ("POST", "/api/auth/login"),
            ("POST", "/api/auth/register"),
            ("POST", "/api/auth/register-company"),
            ("POST", "/api/auth/check-email"),
            ("POST", "/api/auth/refresh"),
            ("POST", "/api/auth/logout"),
            ("GET", "/api/auth/me"),
            ("POST", "/api/auth/change-password"),
        }
        if (request.method, request.path) in allowed:
            return None

        # Only enforce when a JWT is present; public endpoints have none.
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None

        from flask_jwt_extended import verify_jwt_in_request

        verify_jwt_in_request(optional=True)
        # If token is missing/invalid, let the route's own @jwt_required handle it.
        from flask_jwt_extended import get_jwt_identity

        identity = get_jwt_identity()
        if identity is None:
            return None

        from app.models.user import User

        try:
            user_id = int(identity)
        except (TypeError, ValueError):
            return None

        user = User.query.get(user_id)
        if user and user.must_change_password:
            return error_response(
                "Password change required before accessing this resource.",
                status_code=403,
                code="password_change_required",
            )
        return None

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

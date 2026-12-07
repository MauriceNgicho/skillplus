"""Reusable route decorators."""

from functools import wraps

from flask import g, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.models.user import User
from app.utils.responses import error_response


def role_required(*allowed_roles):
    """Require a valid JWT whose user has one of the allowed roles."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            try:
                user_id = int(get_jwt_identity())
            except (TypeError, ValueError):
                return error_response("Invalid token subject", status_code=401)

            user = User.query.get(user_id)
            if not user or not user.is_active:
                return error_response("User not found or inactive", status_code=403)
            if user.role not in allowed_roles:
                return error_response(
                    f'Access denied. Required role: {", ".join(allowed_roles)}',
                    status_code=403,
                    code="forbidden",
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def get_current_user():
    """Return the user referenced by the current JWT, or None."""
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        return None
    return User.query.get(user_id)


def validate(schema):
    """Validate request JSON with a Marshmallow schema before the view runs.

    The cleaned payload is stored in Flask's ``g`` object and can be read with
    :func:`validated_data`.
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            payload = request.get_json(silent=True) or {}
            g.raw_payload = payload
            g.validated_data = schema.load(payload)
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def validated_data():
    """Return the payload cleaned by :func:`validate`."""
    return getattr(g, "validated_data", {})


__all__ = ["get_current_user", "role_required", "validate", "validated_data"]

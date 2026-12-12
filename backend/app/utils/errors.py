"""Centralized API error handling."""

import logging

from marshmallow import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from app.utils.responses import error_response

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Application error with an explicit HTTP status and machine code."""

    def __init__(self, message, status_code=400, code=None, details=None, headers=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        self.headers = headers

    def to_response(self):
        return error_response(
            self.message,
            self.status_code,
            code=self.code,
            details=self.details,
            headers=self.headers,
        )


def register_error_handlers(app, jwt):
    """Attach consistent error handlers to the Flask app and JWT manager."""

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return error.to_response()

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        # Keep the historical 400 contract while exposing the offending field
        # names in the top-level message as well as in `details`.
        fields = ", ".join(sorted(str(key) for key in error.messages))
        message = "Invalid request payload"
        if fields:
            message = f"{message} ({fields})"
        return error_response(
            message,
            status_code=400,
            code="validation_error",
            details=error.messages,
        )

    @app.errorhandler(HTTPException)
    def handle_http_exception(error):
        return error_response(
            error.description or error.name,
            status_code=error.code or 500,
            details=None,
        )

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        logger.exception("Database error: %s", error)
        return error_response(
            "A database error occurred",
            status_code=500,
            code="database_error",
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.exception("Unhandled error: %s", error)
        return error_response(
            "An unexpected error occurred",
            status_code=500,
            code="internal_error",
        )

    @jwt.unauthorized_loader
    def jwt_missing_token(reason):
        return error_response(
            "Authentication token is required",
            status_code=401,
            code="unauthorized",
            details={"reason": reason},
        )

    @jwt.invalid_token_loader
    def jwt_invalid_token(reason):
        return error_response(
            "Authentication token is invalid",
            status_code=422,
            code="invalid_token",
            details={"reason": reason},
        )

    @jwt.expired_token_loader
    def jwt_expired_token(_jwt_header, _jwt_payload):
        return error_response(
            "Authentication token has expired",
            status_code=401,
            code="token_expired",
        )

    @jwt.revoked_token_loader
    def jwt_revoked_token(_jwt_header, _jwt_payload):
        return error_response(
            "Authentication token has been revoked",
            status_code=401,
            code="token_revoked",
        )

    @jwt.needs_fresh_token_loader
    def jwt_fresh_token_required(_jwt_header, _jwt_payload):
        return error_response(
            "A fresh authentication token is required",
            status_code=401,
            code="fresh_token_required",
        )


__all__ = ["ApiError", "register_error_handlers"]

"""Consistent JSON response builders.

All endpoints should return responses created here so clients can rely on a
stable shape:

    success: {"success": true, "message": ..., "data": ..., "meta": ...}
    error:   {"success": false, "error": ..., "code": ..., "details": ...}
"""

from flask import jsonify

from app.utils.progress import enrollment_status_from_progress

ERROR_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    422: "unprocessable_entity",
    500: "internal_error",
}


def success(data=None, message=None, status_code=200, meta=None):
    """Return a successful JSON response."""
    payload = {"success": True}
    if message is not None:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    if meta is not None:
        payload["meta"] = meta
    return jsonify(payload), status_code


def error_response(message, status_code=400, code=None, details=None, headers=None):
    """Return an error JSON response with a stable shape."""
    payload = {
        "success": False,
        "error": message,
        "code": code or ERROR_CODES.get(status_code, "error"),
    }
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code, headers or {}


def paginated(items, page, per_page, total):
    """Build metadata for a paginated collection."""
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": (total + per_page - 1) // per_page if per_page else 0,
        "items": items,
    }


__all__ = [
    "enrollment_status_from_progress",
    "error_response",
    "paginated",
    "success",
]

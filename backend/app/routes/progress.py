"""Lesson and course progress routes."""

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.services import progress_service
from app.utils.decorators import get_current_user

bp = Blueprint("progress", __name__, url_prefix="/api/progress")


@bp.route("/lessons/<int:lesson_id>/complete", methods=["POST"])
@jwt_required()
def mark_lesson_complete(lesson_id):
    """Mark a lesson complete for an enrolled user."""
    payload, status_code = progress_service.mark_lesson_complete(
        get_current_user(), lesson_id
    )
    return jsonify(payload), status_code


@bp.route("/lessons/<int:lesson_id>/incomplete", methods=["POST"])
@jwt_required()
def mark_lesson_incomplete(lesson_id):
    """Undo a lesson completion."""
    payload = progress_service.mark_lesson_incomplete(get_current_user(), lesson_id)
    return jsonify(payload), 200


@bp.route("/courses/<int:course_id>", methods=["GET"])
@jwt_required()
def get_course_progress(course_id):
    """Return the current user's progress for one enrolled course."""
    payload = progress_service.get_course_progress(get_current_user(), course_id)
    return jsonify(payload), 200


@bp.route("/my-progress", methods=["GET"])
@jwt_required()
def get_my_progress():
    """Return a progress summary across all enrolled courses."""
    payload = progress_service.get_my_progress(get_current_user())
    return jsonify(payload), 200


__all__ = ["bp"]

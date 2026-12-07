"""Lesson CRUD, ordering, upload and authenticated content routes."""

import os

from flask import Blueprint, jsonify, request, send_from_directory
from flask_jwt_extended import jwt_required

from app.constants import MANAGER_ROLES
from app.schemas import LessonCreateSchema, LessonUpdateSchema, ReorderSchema
from app.services import lesson_service
from app.utils.decorators import get_current_user, role_required, validate, validated_data

bp = Blueprint("lessons", __name__, url_prefix="/api")


@bp.route("/courses/<int:course_id>/lessons", methods=["GET"])
@jwt_required()
def get_course_lessons(course_id):
    """List lessons for a course, ordered by ``order_index``."""
    payload = lesson_service.list_lessons(get_current_user(), course_id)
    return jsonify(payload), 200


@bp.route("/courses/<int:course_id>/lessons", methods=["POST"])
@jwt_required()
@role_required(*MANAGER_ROLES)
@validate(LessonCreateSchema())
def create_lesson(course_id):
    """Create a lesson and append it to the course."""
    payload, status_code = lesson_service.create_lesson(
        get_current_user(), course_id, validated_data()
    )
    return jsonify(payload), status_code


@bp.route("/lessons/<int:lesson_id>", methods=["GET"])
@jwt_required()
def get_lesson(lesson_id):
    """Return a single lesson."""
    payload = lesson_service.get_lesson(get_current_user(), lesson_id)
    return jsonify(payload), 200


@bp.route("/lessons/<int:lesson_id>", methods=["PUT"])
@jwt_required()
@role_required(*MANAGER_ROLES)
@validate(LessonUpdateSchema())
def update_lesson(lesson_id):
    """Update fields on a lesson the current user owns."""
    payload = lesson_service.update_lesson(
        get_current_user(), lesson_id, validated_data()
    )
    return jsonify(payload), 200


@bp.route("/lessons/<int:lesson_id>", methods=["DELETE"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def delete_lesson(lesson_id):
    """Delete a lesson and close the gap in ordering."""
    payload = lesson_service.delete_lesson(get_current_user(), lesson_id)
    return jsonify(payload), 200


@bp.route("/lessons/<int:lesson_id>/upload", methods=["POST"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def upload_lesson_content(lesson_id):
    """Upload and attach a lesson content file."""
    payload = lesson_service.upload_content(
        get_current_user(), lesson_id, request.files.get("file")
    )
    return jsonify(payload), 200


@bp.route("/lessons/<int:lesson_id>/reorder", methods=["PUT"])
@jwt_required()
@role_required(*MANAGER_ROLES)
@validate(ReorderSchema())
def reorder_lesson(lesson_id):
    """Move a lesson to a new 1-based position."""
    data = validated_data()
    payload, status_code = lesson_service.reorder_lesson(
        get_current_user(), lesson_id, data["new_order"]
    )
    return jsonify(payload), status_code


@bp.route("/lessons/<int:lesson_id>/content", methods=["GET"])
@jwt_required()
def get_lesson_content(lesson_id):
    """Stream a lesson file to an authenticated user in the same company."""
    full_path = lesson_service.get_content_path(get_current_user(), lesson_id)
    return send_from_directory(
        os.path.dirname(full_path),
        os.path.basename(full_path),
        as_attachment=False,
    )


__all__ = ["bp"]

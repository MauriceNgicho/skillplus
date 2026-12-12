"""Enrollment routes."""

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.constants import MANAGER_ROLES
from app.schemas import EnrollSchema
from app.services import enrollment_service
from app.utils.decorators import get_current_user, role_required, validate, validated_data

bp = Blueprint("enrollments", __name__, url_prefix="/api/enrollments")


@bp.route("", methods=["POST"])
@jwt_required()
@validate(EnrollSchema())
def enroll():
    """Enroll the caller, or bulk-enroll users when acting as a manager."""
    payload, status_code = enrollment_service.enroll(
        get_current_user(), validated_data()
    )
    return jsonify(payload), status_code


@bp.route("/my-courses", methods=["GET"])
@jwt_required()
def get_my_courses():
    """List the current user's enrollments with progress information."""
    payload = enrollment_service.list_my_courses(get_current_user())
    return jsonify(payload), 200


@bp.route("/<int:enrollment_id>", methods=["DELETE"])
@jwt_required()
def unenroll(enrollment_id):
    """Remove an enrollment belonging to the caller or a company manager."""
    payload = enrollment_service.unenroll(get_current_user(), enrollment_id)
    return jsonify(payload), 200


@bp.route("/courses/<int:course_id>/students", methods=["GET"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def get_course_students(course_id):
    """List enrolled students and their progress for one course."""
    payload = enrollment_service.course_students(get_current_user(), course_id)
    return jsonify(payload), 200


__all__ = ["bp"]

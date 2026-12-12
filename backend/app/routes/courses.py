"""Course CRUD and publishing routes."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

from app.constants import MANAGER_ROLES
from app.schemas import CourseCreateSchema, CourseUpdateSchema
from app.services import course_service
from app.utils.decorators import get_current_user, role_required, validate, validated_data

bp = Blueprint("courses", __name__, url_prefix="/api/courses")


def _published_filter():
    """Translate ``?is_published=`` into a boolean filter or None."""
    raw_value = request.args.get("is_published")
    if raw_value is None:
        return None
    return raw_value.lower() in ("true", "1", "yes")


@bp.route("", methods=["GET"])
@jwt_required()
def get_courses():
    """List courses in the user's company."""
    payload = course_service.list_courses(get_current_user(), _published_filter())
    return jsonify(payload), 200


@bp.route("/<int:course_id>", methods=["GET"])
@jwt_required()
def get_course(course_id):
    """Return one course with its lessons."""
    payload = course_service.get_course(get_current_user(), course_id)
    return jsonify(payload), 200


@bp.route("", methods=["POST"])
@jwt_required()
@role_required(*MANAGER_ROLES)
@validate(CourseCreateSchema())
def create_course():
    """Create a course owned by the current user's company."""
    payload, status_code = course_service.create_course(
        get_current_user(), validated_data()
    )
    return jsonify(payload), status_code


@bp.route("/<int:course_id>", methods=["PUT"])
@jwt_required()
@role_required(*MANAGER_ROLES)
@validate(CourseUpdateSchema())
def update_course(course_id):
    """Update a course the current user owns (or any course if admin)."""
    payload = course_service.update_course(
        get_current_user(), course_id, validated_data()
    )
    return jsonify(payload), 200


@bp.route("/<int:course_id>", methods=["DELETE"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def delete_course(course_id):
    """Delete a course with no enrollments."""
    payload = course_service.delete_course(get_current_user(), course_id)
    return jsonify(payload), 200


@bp.route("/<int:course_id>/publish", methods=["POST"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def publish_course(course_id):
    """Publish a course that has at least one lesson."""
    payload = course_service.set_published(get_current_user(), course_id, True)
    return jsonify(payload), 200


@bp.route("/<int:course_id>/unpublish", methods=["POST"])
@jwt_required()
@role_required(*MANAGER_ROLES)
def unpublish_course(course_id):
    """Hide a course from employees without removing enrollments."""
    payload = course_service.set_published(get_current_user(), course_id, False)
    return jsonify(payload), 200


__all__ = ["bp"]

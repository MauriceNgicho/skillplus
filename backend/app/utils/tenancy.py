"""Shared tenant-scoping and ownership checks.

Routes and services repeatedly need the same rules:

* a user may only see resources owned by their company;
* employees may only see published courses/lessons;
* managers may only modify courses they created, while admins may modify any
  course in their company.

Keeping those rules here means a tenant-isolation fix only has to be made
once.
"""

from app.constants import MANAGER_ROLES, ROLE_ADMIN, ROLE_EMPLOYEE
from app.models.course import Course
from app.models.lesson import Lesson
from app.utils.errors import ApiError


def is_visible_to(course, user):
    """Return whether ``course`` is visible to ``user``."""
    return bool(course.is_published) or user.role != ROLE_EMPLOYEE


def get_course_for_user(course_id, user, require_visible=True):
    """Return a course in the caller's company or raise a 404 ApiError."""
    course = Course.query.get(course_id)
    if course is None or course.company_id != user.company_id:
        raise ApiError("Course not found", status_code=404)
    if require_visible and not is_visible_to(course, user):
        raise ApiError("Course not found", status_code=404)
    return course


def get_lesson_for_user(lesson_id, user, require_visible=True):
    """Return a lesson in the caller's company or raise a 404 ApiError."""
    lesson = Lesson.query.get(lesson_id)
    if lesson is None:
        raise ApiError("Lesson not found", status_code=404)

    course = lesson.course
    if course is None or course.company_id != user.company_id:
        raise ApiError("Lesson not found", status_code=404)
    if require_visible and not is_visible_to(course, user):
        raise ApiError("Lesson not found", status_code=404)
    return lesson


def ensure_course_manager(course, user, message):
    """Require that ``user`` can manage ``course`` or raise a 403 ApiError."""
    if user.role not in MANAGER_ROLES:
        raise ApiError(message, status_code=403)
    if user.role != ROLE_ADMIN and course.instructor_id != user.id:
        raise ApiError(message, status_code=403)


__all__ = [
    "ensure_course_manager",
    "get_course_for_user",
    "get_lesson_for_user",
    "is_visible_to",
]

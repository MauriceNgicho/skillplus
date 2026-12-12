"""Course CRUD and publishing business logic."""

from app.constants import ROLE_EMPLOYEE
from app.extensions import db
from app.models.course import Course
from app.utils.errors import ApiError
from app.utils.tenancy import ensure_course_manager, get_course_for_user

COURSE_FIELDS = ("title", "description", "thumbnail_url", "is_published")


def list_courses(user, published_filter=None):
    """Return courses visible to ``user`` in their company.

    Employees always see published courses only. Managers and admins can
    narrow the list with ``published_filter`` (``None`` means no filter).
    """
    query = Course.query.filter_by(company_id=user.company_id)
    if user.role == ROLE_EMPLOYEE:
        query = query.filter_by(is_published=True)
    elif published_filter is not None:
        query = query.filter_by(is_published=published_filter)

    courses = query.order_by(Course.created_at.desc()).all()
    return {
        "courses": [course.to_dict(include_stats=True) for course in courses],
        "total": len(courses),
    }


def get_course(user, course_id):
    """Return one visible course with lessons and enrollment stats."""
    course = get_course_for_user(course_id, user)
    return course.to_dict(include_lessons=True, include_stats=True)


def create_course(user, data):
    """Create a course owned by the caller's company."""
    course = Course(
        company_id=user.company_id,
        instructor_id=user.id,
        title=data["title"],
        description=data["description"],
        thumbnail_url=data["thumbnail_url"],
        is_published=data["is_published"],
    )
    db.session.add(course)
    db.session.commit()

    return {
        "message": "Course created successfully",
        "course": course.to_dict(),
    }, 201


def update_course(user, course_id, data):
    """Update a course the caller is allowed to manage."""
    course = get_course_for_user(course_id, user, require_visible=False)
    ensure_course_manager(
        course, user, "You do not have permission to update this course"
    )

    for field in COURSE_FIELDS:
        if field in data:
            setattr(course, field, data[field])
    db.session.commit()

    return {
        "message": "Course updated successfully",
        "course": course.to_dict(),
    }


def delete_course(user, course_id):
    """Delete a course that has no enrollments."""
    course = get_course_for_user(course_id, user, require_visible=False)
    ensure_course_manager(
        course, user, "You do not have permission to delete this course"
    )
    if course.enrollments.count() > 0:
        raise ApiError(
            "Cannot delete course with enrollments. Unpublish it instead",
            status_code=400,
        )

    title = course.title
    db.session.delete(course)
    db.session.commit()
    return {"message": f'Course "{title}" deleted successfully'}


def set_published(user, course_id, publish):
    """Publish or unpublish a course the caller is allowed to manage."""
    course = get_course_for_user(course_id, user, require_visible=False)

    if publish:
        ensure_course_manager(course, user, "Unauthorized")
        if course.lessons.count() == 0:
            raise ApiError("Cannot publish course without lessons", status_code=400)
        course.is_published = True
        message = "Course published successfully"
    else:
        ensure_course_manager(
            course, user, "You do not have permission to unpublish this course"
        )
        course.is_published = False
        message = "Course unpublished successfully"

    db.session.commit()
    return {"message": message, "course": course.to_dict()}


__all__ = [
    "create_course",
    "delete_course",
    "get_course",
    "list_courses",
    "set_published",
    "update_course",
]

"""Enrollment business logic."""

from datetime import datetime

from app.constants import ENROLLMENT_ENROLLED, MANAGER_ROLES
from app.extensions import db
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.user import User
from app.utils.errors import ApiError
from app.utils.tenancy import get_course_for_user


def enroll(user, data):
    """Enroll the caller, or bulk-enroll users when acting as a manager."""
    course = Course.query.get(data["course_id"])
    if course is None or course.company_id != user.company_id:
        raise ApiError("Course not found", status_code=404)
    if not course.is_published:
        raise ApiError("Cannot enroll in unpublished course", status_code=400)

    user_ids = data["user_ids"]
    if user_ids:
        if user.role not in MANAGER_ROLES:
            raise ApiError(
                "Only admins and managers can enroll multiple users",
                status_code=403,
            )
        users_to_enroll = User.query.filter(
            User.id.in_(user_ids),
            User.company_id == user.company_id,
        ).all()
        if len(users_to_enroll) != len(user_ids):
            raise ApiError("Some user IDs are invalid", status_code=400)
    else:
        users_to_enroll = [user]

    enrolled = []
    already_enrolled = []
    for target in users_to_enroll:
        if Enrollment.query.filter_by(
            user_id=target.id, course_id=course.id
        ).first():
            already_enrolled.append({"user_id": target.id, "email": target.email})
            continue

        db.session.add(
            Enrollment(
                user_id=target.id,
                course_id=course.id,
                enrolled_at=datetime.utcnow(),
                status=ENROLLMENT_ENROLLED,
            )
        )
        enrolled.append({"user_id": target.id, "email": target.email})

    db.session.commit()
    return {
        "message": "Enrollment process completed",
        "enrolled": enrolled,
        "already_enrolled": already_enrolled,
        "course": {"id": course.id, "title": course.title},
    }, 201


def list_my_courses(user):
    """Return the caller's enrollments with progress information."""
    enrollments = sorted(
        Enrollment.query.filter_by(user_id=user.id).all(),
        key=lambda item: item.enrolled_at,
        reverse=True,
    )
    courses_data = [
        enrollment.to_dict(include_course=True, include_progress=True)
        for enrollment in enrollments
    ]
    # `total_enrolments` is kept for frontend compatibility.
    return {
        "enrollments": courses_data,
        "total_enrolments": len(courses_data),
    }


def unenroll(user, enrollment_id):
    """Remove an enrollment belonging to the caller or a company manager."""
    enrollment = Enrollment.query.get(enrollment_id)
    if enrollment is None or enrollment.course.company_id != user.company_id:
        raise ApiError("Enrollment not found", status_code=404)
    if enrollment.user_id != user.id and user.role not in MANAGER_ROLES:
        raise ApiError("You can only unenroll yourself", status_code=403)

    course_title = enrollment.course.title
    user_email = enrollment.user.email
    db.session.delete(enrollment)
    db.session.commit()
    return {
        "message": f'Successfully unenrolled {user_email} from "{course_title}"'
    }


def course_students(user, course_id):
    """List enrolled students and their progress for one course."""
    course = get_course_for_user(course_id, user, require_visible=False)
    enrollments = sorted(
        Enrollment.query.filter_by(course_id=course.id).all(),
        key=lambda item: item.enrolled_at,
        reverse=True,
    )

    students = []
    for enrollment in enrollments:
        progress_data = enrollment.to_dict(include_progress=True)
        students.append(
            {
                "enrollment_id": enrollment.id,
                "user": enrollment.user.to_dict(),
                "enrolled_at": enrollment.enrolled_at.isoformat(),
                "status": enrollment.status,
                "progress": {
                    "completed_lessons": progress_data.get("completed_lessons", 0),
                    "total_lessons": progress_data.get("total_lessons", 0),
                    "progress_percentage": progress_data.get(
                        "progress_percentage", 0
                    ),
                },
            }
        )

    return {
        "course": {"id": course.id, "title": course.title},
        "students": students,
        "total": len(students),
    }


__all__ = ["course_students", "enroll", "list_my_courses", "unenroll"]

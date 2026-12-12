"""Lesson and course progress business logic."""

from datetime import datetime

from app.constants import (
    ENROLLMENT_COMPLETED,
    ENROLLMENT_ENROLLED,
    ENROLLMENT_IN_PROGRESS,
)
from app.extensions import db
from app.models.enrollment import Enrollment
from app.models.lesson import Lesson
from app.models.lesson_progress import LessonProgress
from app.utils.errors import ApiError
from app.utils.progress import (
    enrollment_status_from_progress,
    progress_percentage,
)
from app.utils.tenancy import get_course_for_user, get_lesson_for_user


def _completed_lesson_count(user_id, course_id):
    """Count completed lessons for one user in one course."""
    return (
        LessonProgress.query.filter_by(user_id=user_id, completed=True)
        .join(Lesson)
        .filter(Lesson.course_id == course_id)
        .count()
    )


def mark_lesson_complete(user, lesson_id):
    """Mark a lesson complete for an enrolled user."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    enrollment = Enrollment.query.filter_by(
        user_id=user.id, course_id=lesson.course_id
    ).first()
    if enrollment is None:
        raise ApiError(
            "You must be enrolled in this course to mark lessons complete",
            status_code=403,
        )

    progress = LessonProgress.query.filter_by(
        user_id=user.id, lesson_id=lesson_id
    ).first()
    if progress is None:
        progress = LessonProgress(
            user_id=user.id,
            lesson_id=lesson_id,
            completed=True,
            completed_at=datetime.utcnow(),
        )
        db.session.add(progress)
    elif progress.completed:
        return {
            "message": "Lesson already marked as complete",
            "progress": progress.to_dict(),
        }, 200
    else:
        progress.completed = True
        progress.completed_at = datetime.utcnow()

    if enrollment.status == ENROLLMENT_ENROLLED:
        enrollment.status = ENROLLMENT_IN_PROGRESS
    db.session.commit()

    total_lessons = lesson.course.lessons.count()
    completed_lessons = _completed_lesson_count(user.id, lesson.course_id)
    percentage = progress_percentage(completed_lessons, total_lessons)

    if completed_lessons == total_lessons:
        enrollment.status = ENROLLMENT_COMPLETED
        db.session.commit()

    return {
        "message": "Lesson marked as complete",
        "progress": progress.to_dict(),
        "course_progress": {
            "completed_lessons": completed_lessons,
            "total_lessons": total_lessons,
            "progress_percentage": percentage,
            "course_status": enrollment.status,
        },
    }, 200


def mark_lesson_incomplete(user, lesson_id):
    """Undo a lesson completion."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    progress = LessonProgress.query.filter_by(
        user_id=user.id, lesson_id=lesson_id
    ).first()
    if progress is None or not progress.completed:
        raise ApiError("Lesson is not marked as complete", status_code=400)

    progress.completed = False
    progress.completed_at = None

    enrollment = Enrollment.query.filter_by(
        user_id=user.id, course_id=lesson.course_id
    ).first()
    if enrollment and enrollment.status == ENROLLMENT_COMPLETED:
        enrollment.status = ENROLLMENT_IN_PROGRESS

    db.session.commit()
    return {
        "message": "Lesson marked as incomplete",
        "progress": progress.to_dict(),
    }


def get_course_progress(user, course_id):
    """Return the caller's progress for one enrolled course."""
    course = get_course_for_user(course_id, user, require_visible=False)
    enrollment = Enrollment.query.filter_by(
        user_id=user.id, course_id=course_id
    ).first()
    if enrollment is None:
        raise ApiError("You are not enrolled in this course", status_code=403)

    lessons = course.lessons.order_by(Lesson.order_index).all()
    progress_records = LessonProgress.query.filter_by(user_id=user.id).filter(
        LessonProgress.lesson_id.in_([lesson.id for lesson in lessons])
    ).all()
    progress_by_lesson = {record.lesson_id: record for record in progress_records}

    lessons_with_progress = []
    for lesson in lessons:
        lesson_data = lesson.to_dict()
        progress = progress_by_lesson.get(lesson.id)
        lesson_data["completed"] = bool(progress and progress.completed)
        lesson_data["completed_at"] = (
            progress.completed_at.isoformat()
            if progress and progress.completed_at
            else None
        )
        lessons_with_progress.append(lesson_data)

    total_lessons = len(lessons)
    completed_lessons = sum(1 for lesson in lessons_with_progress if lesson["completed"])
    percentage = progress_percentage(completed_lessons, total_lessons)

    return {
        "course": {
            "id": course.id,
            "title": course.title,
            "description": course.description,
        },
        "enrollment": {
            "enrolled_at": enrollment.enrolled_at.isoformat(),
            "status": enrollment.status,
        },
        "progress": {
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "progress_percentage": percentage,
        },
        "lessons": lessons_with_progress,
    }


def get_my_progress(user):
    """Return a progress summary across all enrolled courses."""
    enrollments = Enrollment.query.filter_by(user_id=user.id).all()

    courses_progress = []
    completed_courses = 0
    in_progress_courses = 0
    not_started_courses = 0

    for enrollment in enrollments:
        course = enrollment.course
        total_lessons = course.lessons.count()
        completed_lessons = _completed_lesson_count(user.id, course.id)
        percentage = progress_percentage(completed_lessons, total_lessons)

        status = enrollment_status_from_progress(completed_lessons, total_lessons)
        if status == ENROLLMENT_COMPLETED:
            completed_courses += 1
        elif status == ENROLLMENT_IN_PROGRESS:
            in_progress_courses += 1
        else:
            not_started_courses += 1
            # The dashboard uses a friendlier label than the stored status.
            status = "not_started"

        courses_progress.append(
            {
                "course": {
                    "id": course.id,
                    "title": course.title,
                    "thumbnail_url": course.thumbnail_url,
                },
                "enrolled_at": enrollment.enrolled_at.isoformat(),
                "status": status,
                "progress": {
                    "completed_lessons": completed_lessons,
                    "total_lessons": total_lessons,
                    "progress_percentage": percentage,
                },
            }
        )

    return {
        "summary": {
            "total_courses": len(enrollments),
            "completed_courses": completed_courses,
            "in_progress_courses": in_progress_courses,
            "not_started_courses": not_started_courses,
        },
        "courses": courses_progress,
    }


__all__ = [
    "get_course_progress",
    "get_my_progress",
    "mark_lesson_complete",
    "mark_lesson_incomplete",
]

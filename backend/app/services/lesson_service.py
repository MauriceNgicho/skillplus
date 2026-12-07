"""Lesson CRUD, ordering, upload and content-access business logic."""

import os
from datetime import datetime

from flask import current_app
from werkzeug.utils import secure_filename

from app.constants import (
    ALLOWED_EXTENSIONS,
    CONTENT_DOCUMENT,
    CONTENT_TEXT,
    CONTENT_VIDEO,
    DOCUMENT_EXTENSIONS,
    VIDEO_EXTENSIONS,
)
from app.extensions import db
from app.models.lesson import Lesson
from app.utils.errors import ApiError
from app.utils.tenancy import (
    ensure_course_manager,
    get_course_for_user,
    get_lesson_for_user,
)

LESSON_FIELDS = (
    "title",
    "description",
    "content_type",
    "content_url",
    "duration_minutes",
)


def allowed_file(filename):
    """Return True when the filename has an allowed extension."""
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def content_type_for(filename):
    """Infer the lesson content type from a filename extension."""
    extension = filename.rsplit(".", 1)[1].lower()
    if extension in VIDEO_EXTENSIONS:
        return CONTENT_VIDEO
    if extension in DOCUMENT_EXTENSIONS:
        return CONTENT_DOCUMENT
    return CONTENT_TEXT


def resolve_stored_path(content_url):
    """Resolve a stored ``/uploads/...`` URL to a safe absolute path."""
    if not content_url:
        return None

    relative = content_url.lstrip("/")
    prefix = "uploads/"
    if relative.startswith(prefix):
        relative = relative[len(prefix) :]

    upload_root = os.path.realpath(current_app.config["UPLOAD_FOLDER"])
    full_path = os.path.realpath(os.path.join(upload_root, relative))
    if not full_path.startswith(upload_root + os.sep):
        return None
    return full_path


def list_lessons(user, course_id):
    """Return the ordered lessons for a visible course."""
    course = get_course_for_user(course_id, user)
    lessons = course.lessons.order_by(Lesson.order_index).all()
    return {
        "lessons": [lesson.to_dict() for lesson in lessons],
        "total": len(lessons),
        "course": {"id": course.id, "title": course.title},
    }


def create_lesson(user, course_id, data):
    """Create a lesson and append it to the course."""
    course = get_course_for_user(course_id, user, require_visible=False)
    ensure_course_manager(
        course,
        user,
        "You do not have permission to create a lesson for this course",
    )

    max_order = (
        db.session.query(db.func.max(Lesson.order_index))
        .filter_by(course_id=course_id)
        .scalar()
    )
    lesson = Lesson(
        course_id=course_id,
        title=data["title"],
        description=data["description"],
        content_type=data["content_type"],
        content_url=data["content_url"],
        duration_minutes=data["duration_minutes"],
        order_index=(max_order or 0) + 1,
    )
    db.session.add(lesson)
    db.session.commit()

    return {
        "message": "Lesson created successfully",
        "lesson": lesson.to_dict(),
    }, 201


def get_lesson(user, lesson_id):
    """Return a single visible lesson."""
    return get_lesson_for_user(lesson_id, user).to_dict()


def update_lesson(user, lesson_id, data):
    """Update fields on a lesson the caller is allowed to manage."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    ensure_course_manager(
        lesson.course, user, "You do not have permission to update this lesson"
    )

    for field in LESSON_FIELDS:
        if field in data:
            setattr(lesson, field, data[field])
    db.session.commit()

    return {
        "message": "Lesson updated successfully",
        "lesson": lesson.to_dict(),
    }


def delete_lesson(user, lesson_id):
    """Delete a lesson and close the gap in ordering."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    ensure_course_manager(
        lesson.course, user, "Only the course creator can delete lessons"
    )

    course_id = lesson.course_id
    deleted_order = lesson.order_index
    title = lesson.title

    db.session.delete(lesson)
    db.session.flush()

    later_lessons = (
        Lesson.query.filter_by(course_id=course_id)
        .filter(Lesson.order_index > deleted_order)
        .order_by(Lesson.order_index)
        .all()
    )
    for remaining in later_lessons:
        remaining.order_index -= 1
    db.session.commit()

    return {
        "message": f'Lesson "{title}" deleted successfully',
        "reordered_count": len(later_lessons),
    }


def upload_content(user, lesson_id, file):
    """Save an uploaded file and attach it to the lesson."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    ensure_course_manager(
        lesson.course, user, "Only the course creator can upload content"
    )

    if file is None:
        raise ApiError("No file provided", status_code=400)
    if file.filename == "":
        raise ApiError("No file selected", status_code=400)
    if not allowed_file(file.filename):
        raise ApiError(
            "File type not allowed. Allowed types: "
            + ", ".join(sorted(ALLOWED_EXTENSIONS)),
            status_code=400,
        )

    filename = secure_filename(file.filename)
    upload_dir = os.path.join(
        current_app.config["UPLOAD_FOLDER"], "courses", str(lesson.course_id)
    )
    os.makedirs(upload_dir, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    name, extension = os.path.splitext(filename)
    unique_filename = f"{name}_{timestamp}{extension}"
    file.save(os.path.join(upload_dir, unique_filename))

    lesson.content_url = f"/uploads/courses/{lesson.course_id}/{unique_filename}"
    lesson.content_type = content_type_for(filename)
    db.session.commit()

    return {
        "message": "File uploaded successfully",
        "lesson": lesson.to_dict(),
        "file": {
            "filename": unique_filename,
            "path": lesson.content_url,
            "type": lesson.content_type,
        },
    }


def reorder_lesson(user, lesson_id, new_order):
    """Move a lesson to a new 1-based position."""
    lesson = get_lesson_for_user(lesson_id, user, require_visible=False)
    ensure_course_manager(
        lesson.course, user, "Only the course creator can reorder lessons"
    )

    old_order = lesson.order_index
    total_lessons = Lesson.query.filter_by(course_id=lesson.course_id).count()
    if new_order > total_lessons:
        raise ApiError(
            f"new_order cannot exceed total lessons ({total_lessons})",
            status_code=400,
        )
    if new_order == old_order:
        return {
            "message": "Lesson is already at this position",
            "lesson": lesson.to_dict(),
        }, 200

    if new_order < old_order:
        to_shift = (
            Lesson.query.filter_by(course_id=lesson.course_id)
            .filter(Lesson.order_index >= new_order)
            .filter(Lesson.order_index < old_order)
            .all()
        )
        for other in to_shift:
            other.order_index += 1
    else:
        to_shift = (
            Lesson.query.filter_by(course_id=lesson.course_id)
            .filter(Lesson.order_index > old_order)
            .filter(Lesson.order_index <= new_order)
            .all()
        )
        for other in to_shift:
            other.order_index -= 1

    lesson.order_index = new_order
    db.session.commit()
    return {
        "message": f"Lesson moved from position {old_order} to {new_order}",
        "lesson": lesson.to_dict(),
        "shifted_count": len(to_shift),
    }, 200


def get_content_path(user, lesson_id):
    """Return the safe filesystem path for a visible lesson's content file."""
    lesson = get_lesson_for_user(lesson_id, user)
    if not lesson.content_url:
        raise ApiError("No content available for this lesson", status_code=404)

    full_path = resolve_stored_path(lesson.content_url)
    if not full_path or not os.path.exists(full_path):
        raise ApiError("Content file not found", status_code=404)
    return full_path


__all__ = [
    "allowed_file",
    "content_type_for",
    "create_lesson",
    "delete_lesson",
    "get_content_path",
    "get_lesson",
    "list_lessons",
    "reorder_lesson",
    "resolve_stored_path",
    "update_lesson",
    "upload_content",
]

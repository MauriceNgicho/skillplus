"""Pure progress calculations shared by services and response helpers."""

from app.constants import (
    ENROLLMENT_COMPLETED,
    ENROLLMENT_ENROLLED,
    ENROLLMENT_IN_PROGRESS,
)


def progress_percentage(completed_lessons, total_lessons):
    """Return a rounded 0-100 percentage."""
    if not total_lessons:
        return 0
    return round((completed_lessons / total_lessons) * 100, 2)


def enrollment_status_from_progress(completed_lessons, total_lessons):
    """Map lesson counts to the canonical enrollment status.

    This is the single source of truth for progress-derived status so the
    enrollment and progress endpoints cannot disagree.
    """
    if total_lessons and completed_lessons >= total_lessons:
        return ENROLLMENT_COMPLETED
    if completed_lessons > 0:
        return ENROLLMENT_IN_PROGRESS
    return ENROLLMENT_ENROLLED


__all__ = ["enrollment_status_from_progress", "progress_percentage"]

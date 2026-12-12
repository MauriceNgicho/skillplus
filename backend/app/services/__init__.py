"""Business-logic services used by the API routes.

Routes should validate input, call one of these services, and serialize the
result. Business rules, database writes and tenant checks belong here.
"""

from app.services import (
    auth_service,
    course_service,
    enrollment_service,
    lesson_service,
    progress_service,
)

__all__ = [
    "auth_service",
    "course_service",
    "enrollment_service",
    "lesson_service",
    "progress_service",
]

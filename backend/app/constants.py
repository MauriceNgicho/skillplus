"""Application-wide constants.

Keeping these in one place avoids string-literal drift between routes,
services, models and tests.
"""

ROLE_ADMIN = "admin"
ROLE_MANAGER = "manager"
ROLE_EMPLOYEE = "employee"
ROLES = (ROLE_ADMIN, ROLE_MANAGER, ROLE_EMPLOYEE)
MANAGER_ROLES = (ROLE_ADMIN, ROLE_MANAGER)

ENROLLMENT_ENROLLED = "enrolled"
ENROLLMENT_IN_PROGRESS = "in_progress"
ENROLLMENT_COMPLETED = "completed"
ENROLLMENT_DROPPED = "dropped"
ENROLLMENT_STATUSES = (
    ENROLLMENT_ENROLLED,
    ENROLLMENT_IN_PROGRESS,
    ENROLLMENT_COMPLETED,
    ENROLLMENT_DROPPED,
)

CONTENT_VIDEO = "video"
CONTENT_DOCUMENT = "document"
CONTENT_TEXT = "text"
CONTENT_QUIZ = "quiz"
CONTENT_TYPES = (CONTENT_VIDEO, CONTENT_DOCUMENT, CONTENT_TEXT, CONTENT_QUIZ)

VIDEO_EXTENSIONS = frozenset({"mp4", "mov", "avi", "mkv", "webm"})
DOCUMENT_EXTENSIONS = frozenset(
    {"pdf", "doc", "docx", "txt", "csv", "xls", "xlsx", "ppt", "pptx"}
)
ALLOWED_EXTENSIONS = VIDEO_EXTENSIONS | DOCUMENT_EXTENSIONS

MAX_PASSWORD_LENGTH = 128
MIN_PASSWORD_LENGTH = 8

DEFAULT_COMPANY_PLAN = "basic"
DEFAULT_COMPANY_MAX_USERS = 20

# Subscription plans offered at company registration.
# Keep keys stable: they are stored on Company.subscription_plan.
SUBSCRIPTION_PLANS = {
    "basic": {
        "name": "Starter",
        "price_monthly_usd": 0,
        "max_users": 20,
        "features": ["Up to 20 team members", "Course creation", "Progress tracking", "Email support"],
    },
    "pro": {
        "name": "Growth",
        "price_monthly_usd": 29,
        "max_users": 100,
        "features": ["Up to 100 team members", "Everything in Starter", "Manager & admin roles", "Priority support"],
    },
    "business": {
        "name": "Business",
        "price_monthly_usd": 79,
        "max_users": 500,
        "features": ["Up to 500 team members", "Everything in Growth", "Advanced onboarding", "Dedicated support"],
    },
}
SUBSCRIPTION_PLAN_KEYS = tuple(SUBSCRIPTION_PLANS.keys())


__all__ = [
    "ALLOWED_EXTENSIONS",
    "CONTENT_DOCUMENT",
    "CONTENT_QUIZ",
    "CONTENT_TEXT",
    "CONTENT_TYPES",
    "CONTENT_VIDEO",
    "DEFAULT_COMPANY_MAX_USERS",
    "DEFAULT_COMPANY_PLAN",
    "SUBSCRIPTION_PLAN_KEYS",
    "SUBSCRIPTION_PLANS",
    "DOCUMENT_EXTENSIONS",
    "ENROLLMENT_COMPLETED",
    "ENROLLMENT_DROPPED",
    "ENROLLMENT_ENROLLED",
    "ENROLLMENT_IN_PROGRESS",
    "ENROLLMENT_STATUSES",
    "MANAGER_ROLES",
    "MAX_PASSWORD_LENGTH",
    "MIN_PASSWORD_LENGTH",
    "ROLE_ADMIN",
    "ROLE_EMPLOYEE",
    "ROLE_MANAGER",
    "ROLES",
    "VIDEO_EXTENSIONS",
]

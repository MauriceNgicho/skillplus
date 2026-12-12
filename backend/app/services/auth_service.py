"""Authentication and account business logic."""

from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy import func

from app.constants import ROLE_EMPLOYEE
from app.extensions import db
from app.models.company import Company
from app.models.user import User
from app.utils.errors import ApiError


def _company_for_new_user(data, requesting_user=None):
    """Validate the target company for a new user creation request."""
    if requesting_user is not None and data["company_id"] != requesting_user.company_id:
        raise ApiError(
            "You can only create users in your own company", status_code=403
        )

    company = Company.query.get(data["company_id"])
    if company is None:
        raise ApiError("Company not found", status_code=404)
    if not company.is_active:
        raise ApiError("Company is inactive", status_code=403)
    return company


def _create_user(data, company):
    """Shared creation steps for public and admin-created users."""
    active_user_count = User.query.filter_by(
        company_id=company.id, is_active=True
    ).count()
    if active_user_count >= company.max_users:
        raise ApiError(
            f"Company has reached maximum user limit ({company.max_users})",
            status_code=403,
        )

    if User.query.filter_by(company_id=company.id, email=data["email"]).first():
        raise ApiError(
            "User with this email already exists in the company", status_code=400
        )

    user = User(
        company_id=company.id,
        email=data["email"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        role=data["role"],
    )
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()

    return {
        "message": "User created successfully",
        "user": user.to_dict(include_company=True),
    }, 201


def register_user(data):
    """Create a new employee account in an existing active company."""
    if data["role"] != ROLE_EMPLOYEE:
        raise ApiError(
            "Only employees can self-register", status_code=403, code="forbidden"
        )

    company = _company_for_new_user(data)
    return _create_user(data, company)


def admin_create_user(data, requesting_user):
    """Create any role in the admin's own company."""
    company = _company_for_new_user(data, requesting_user)
    return _create_user(data, company)


def _login_candidates(data):
    """Return users matching an email and any supplied company identifier."""
    query = User.query.filter_by(email=data["email"])
    if data.get("company_id") is not None:
        query = query.filter_by(company_id=data["company_id"])
    if data.get("subdomain"):
        query = query.join(Company).filter(
            func.lower(Company.subdomain) == data["subdomain"]
        )
    return query.all()


def authenticate_user(data):
    """Verify credentials and issue access/refresh tokens."""
    users = _login_candidates(data)
    if not users:
        raise ApiError("Invalid email or password", status_code=401)
    if len(users) > 1:
        raise ApiError(
            "Company identifier required: this email exists in multiple companies. "
            "Provide company_id or subdomain.",
            status_code=400,
            code="ambiguous_email",
        )

    user = users[0]
    if not user.check_password(data["password"]):
        raise ApiError("Invalid email or password", status_code=401)
    if not user.is_active:
        raise ApiError(
            "Account is inactive. Contact your administrator.", status_code=403
        )
    if not user.company.is_active:
        raise ApiError("Company account is inactive", status_code=403)

    # JWT 'sub' must be a string; user_lookup_callback casts it back to int.
    identity = str(user.id)
    claims = {"token_version": user.token_version or 0}
    return {
        "access_token": create_access_token(identity=identity, additional_claims=claims),
        "refresh_token": create_refresh_token(identity=identity, additional_claims=claims),
        "user": user.to_dict(include_company=True),
    }, 200


def refresh_access_token(user_id):
    """Issue a new access token for a still-active user."""
    try:
        parsed_id = int(user_id)
    except (TypeError, ValueError):
        raise ApiError("Invalid token subject", status_code=401)

    user = User.query.get(parsed_id)
    if user is None or not user.is_active:
        raise ApiError("User not found or inactive", status_code=401)
    if not user.company.is_active:
        raise ApiError("Company account is inactive", status_code=403)

    return {
        "access_token": create_access_token(
            identity=str(user.id),
            additional_claims={"token_version": user.token_version or 0},
        )
    }, 200


def get_user_profile(user):
    """Serialize the current user's profile."""
    if user is None:
        raise ApiError("User not found", status_code=404)
    return user.to_dict(include_company=True)


def revoke_user_tokens(user):
    """Invalidate all tokens issued to ``user`` before this logout."""
    if user is None:
        raise ApiError("User not found", status_code=404)

    user.token_version = (user.token_version or 0) + 1
    db.session.commit()
    return {"message": "Logged out successfully"}, 200


def change_password(user, data):
    """Change the current user's password after verifying the old one."""
    if user is None:
        raise ApiError("User not found", status_code=404)
    if not user.check_password(data["current_password"]):
        raise ApiError("Current password is incorrect", status_code=401)

    user.set_password(data["new_password"])
    db.session.commit()
    return {"message": "Password changed successfully"}, 200


def email_exists(data):
    """Check whether an email is already used inside a company."""
    exists = (
        User.query.filter_by(company_id=data["company_id"], email=data["email"]).first()
        is not None
    )
    return {"exists": exists}, 200


__all__ = [
    "admin_create_user",
    "authenticate_user",
    "change_password",
    "email_exists",
    "get_user_profile",
    "refresh_access_token",
    "register_user",
    "revoke_user_tokens",
]

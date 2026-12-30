"""Authentication and account business logic."""

import secrets
from datetime import datetime

from flask_jwt_extended import create_access_token, create_refresh_token
from sqlalchemy import func

from app.constants import ROLE_ADMIN, ROLE_EMPLOYEE, SUBSCRIPTION_PLANS, DEFAULT_COMPANY_PLAN
from app.extensions import bcrypt, db
from app.models.company import Company
from app.models.user import User
from app.utils.errors import ApiError


def _company_by_id_for_admin(data, requesting_user):
    """Resolve and validate the target company for admin-created users."""
    if data["company_id"] != requesting_user.company_id:
        raise ApiError(
            "You can only create users in your own company", status_code=403
        )

    company = Company.query.get(data["company_id"])
    if company is None:
        raise ApiError("Company not found", status_code=404)
    if not company.is_active:
        raise ApiError("Company is inactive", status_code=403)
    return company


def _company_by_subdomain(subdomain):
    """Resolve a company by its public subdomain."""
    company = Company.query.filter(
        func.lower(Company.subdomain) == subdomain.lower()
    ).first()
    if company is None:
        raise ApiError("Company not found", status_code=404)
    if not company.is_active:
        raise ApiError("Company is inactive", status_code=403)
    return company


def _generate_join_code(length: int = 6) -> str:
    """Generate a readable, URL-safe join code."""
    # Exclude '0', 'O', '1', and 'l' for readability.
    SAFE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    return "".join(secrets.choice(SAFE_ALPHABET) for _ in range(length))


def _hash_join_code(join_code):
    return bcrypt.generate_password_hash(join_code).decode("utf-8")


def _join_code_matches(company, join_code):
    if not company.join_code_hash or not join_code:
        return False
    return bcrypt.check_password_hash(company.join_code_hash, join_code)


def _generate_temp_password():
    """Generate a random temporary password shown once to the admin."""
    return secrets.token_urlsafe(12)


def _issue_tokens(user):
    identity = str(user.id)
    claims = {"token_version": user.token_version or 0}
    return {
        "access_token": create_access_token(identity=identity, additional_claims=claims),
        "refresh_token": create_refresh_token(identity=identity, additional_claims=claims),
    }


def _ensure_company_can_add_user(company):
    active_user_count = User.query.filter_by(
        company_id=company.id, is_active=True
    ).count()
    if active_user_count >= company.max_users:
        raise ApiError(
            f"Company has reached maximum user limit ({company.max_users})",
            status_code=403,
        )


def _ensure_email_available(company_id, email):
    if User.query.filter_by(company_id=company_id, email=email).first():
        raise ApiError(
            "User with this email already exists in the company", status_code=400
        )


def register_user(_data):
    """Public employee self-registration is disabled."""
    raise ApiError(
        "Employee self-registration is disabled. Ask your company admin to create your account.",
        status_code=403,
        code="self_registration_disabled",
    )


def register_company(data):
    """Public signup: create a new tenant and its first admin user."""
    existing = Company.query.filter(
        func.lower(Company.subdomain) == data["subdomain"].lower()
    ).first()
    if existing:
        raise ApiError("A company with this subdomain already exists", status_code=400)

    plan_key = (data.get("subscription_plan") or DEFAULT_COMPANY_PLAN).lower()
    plan = SUBSCRIPTION_PLANS.get(plan_key, SUBSCRIPTION_PLANS[DEFAULT_COMPANY_PLAN])

    company = Company(
        name=data["company_name"],
        subdomain=data["subdomain"].lower(),
        is_active=True,
        self_registration_enabled=False,
        subscription_plan=plan_key,
        max_users=plan["max_users"],
    )
    db.session.add(company)
    db.session.flush()

    admin = User(
        company_id=company.id,
        email=data["admin_email"],
        first_name=data["admin_first_name"],
        last_name=data["admin_last_name"],
        role=ROLE_ADMIN,
        must_change_password=False,
    )
    admin.set_password(data["admin_password"])
    db.session.add(admin)
    db.session.commit()

    tokens = _issue_tokens(admin)
    return {
        "message": "Company created successfully",
        "company": company.to_dict(),
        "user": admin.to_dict(include_company=True),
        "active_tenant_id": company.id,
        "must_change_password": False,
        **tokens,
    }, 201


def admin_create_user(data, requesting_user):
    """Create a user in the admin's company with a temporary password."""
    company = _company_by_id_for_admin(data, requesting_user)
    _ensure_company_can_add_user(company)
    _ensure_email_available(company.id, data["email"])

    temp_password = data.get("password") or _generate_temp_password()
    user = User(
        company_id=company.id,
        email=data["email"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        role=data["role"],
        must_change_password=True,
    )
    user.set_password(temp_password)
    db.session.add(user)
    db.session.commit()

    return {
        "message": "User created successfully. Share the temporary password securely.",
        "user": user.to_dict(include_company=True),
        "temporary_password": temp_password,
        "must_change_password": True,
    }, 201


def get_join_code_status(user):
    """Return join-code/self-registration status for the admin's company."""
    company = Company.query.get(user.company_id)
    if company is None:
        raise ApiError("Company not found", status_code=404)
    return {
        "subdomain": company.subdomain,
        "self_registration_enabled": company.self_registration_enabled,
        "has_join_code": company.join_code_hash is not None,
        "join_code_updated_at": (
            company.join_code_updated_at.isoformat()
            if company.join_code_updated_at
            else None
        ),
    }


def rotate_join_code(user):
    """Generate a new join code and enable self-registration."""
    company = Company.query.get(user.company_id)
    if company is None:
        raise ApiError("Company not found", status_code=404)

    join_code = _generate_join_code()
    company.join_code_hash = _hash_join_code(join_code)
    company.join_code_updated_at = datetime.utcnow()
    company.self_registration_enabled = True
    db.session.commit()

    return {
        "message": "Join code generated. Share it with employees who need to register.",
        "join_code": join_code,
        "self_registration_enabled": True,
        "join_code_updated_at": company.join_code_updated_at.isoformat(),
    }, 200


def disable_self_registration(user):
    """Disable public self-registration for the admin's company."""
    company = Company.query.get(user.company_id)
    if company is None:
        raise ApiError("Company not found", status_code=404)

    company.self_registration_enabled = False
    db.session.commit()
    return {
        "message": "Self-registration disabled",
        "self_registration_enabled": False,
        "has_join_code": company.join_code_hash is not None,
    }, 200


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

    tokens = _issue_tokens(user)
    return {
        **tokens,
        "user": user.to_dict(include_company=True),
        "active_tenant_id": user.company_id,
        "role": user.role,
        "must_change_password": bool(user.must_change_password),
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
    user.must_change_password = False
    # Rotate token version so old tokens (including the current one) are invalid.
    user.token_version = (user.token_version or 0) + 1
    db.session.commit()

    tokens = _issue_tokens(user)
    return {
        "message": "Password changed successfully",
        "user": user.to_dict(include_company=True),
        "active_tenant_id": user.company_id,
        "role": user.role,
        "must_change_password": False,
        **tokens,
    }, 200


def email_exists(data):
    """Check whether an email is already used inside a company."""
    company = Company.query.filter(
        func.lower(Company.subdomain) == data["subdomain"].lower()
    ).first()
    if company is None:
        # Keep response shape simple; don't leak company details beyond existence.
        return {"exists": False, "company_found": False}, 200

    exists = (
        User.query.filter_by(company_id=company.id, email=data["email"]).first()
        is not None
    )
    return {"exists": exists, "company_found": True}, 200


__all__ = [
    "admin_create_user",
    "authenticate_user",
    "change_password",
    "disable_self_registration",
    "email_exists",
    "get_join_code_status",
    "get_user_profile",
    "refresh_access_token",
    "register_company",
    "register_user",
    "revoke_user_tokens",
    "rotate_join_code",
]

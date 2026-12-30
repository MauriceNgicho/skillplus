"""Authentication and account routes."""

from flask import Blueprint, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required

from app.constants import ROLE_ADMIN, SUBSCRIPTION_PLANS
from app.schemas import (
    AdminCreateUserSchema,
    ChangePasswordSchema,
    CheckEmailSchema,
    LoginSchema,
    RegisterCompanySchema,
    RegisterSchema,
)
from app.services import auth_service
from app.utils.decorators import (
    get_current_user,
    role_required,
    validate,
    validated_data,
)

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.route("/register", methods=["POST"])
@validate(RegisterSchema())
def register():
    """Employee self-registration is disabled."""
    payload, status_code = auth_service.register_user(validated_data())
    return jsonify(payload), status_code


@bp.route("/plans", methods=["GET"])
def plans():
    """Public subscription plan catalog offered at company registration."""
    return jsonify({
        "currency": "USD",
        "billing_period": "month",
        "plans": [
            {"key": key, **plan}
            for key, plan in SUBSCRIPTION_PLANS.items()
        ],
    }), 200


@bp.route("/register-company", methods=["POST"])
@validate(RegisterCompanySchema())
def register_company():
    """Public company signup: create tenant + first admin."""
    payload, status_code = auth_service.register_company(validated_data())
    return jsonify(payload), status_code


@bp.route("/users", methods=["POST"])
@jwt_required()
@role_required(ROLE_ADMIN)
@validate(AdminCreateUserSchema())
def admin_create_user():
    """Create a user (including privileged roles) in the admin's company."""
    payload, status_code = auth_service.admin_create_user(
        validated_data(), get_current_user()
    )
    return jsonify(payload), status_code


@bp.route("/login", methods=["POST"])
@validate(LoginSchema())
def login():
    """Authenticate a user and return access and refresh tokens."""
    payload, status_code = auth_service.authenticate_user(validated_data())
    return jsonify(payload), status_code


@bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    """Issue a new access token from a valid refresh token."""
    payload, status_code = auth_service.refresh_access_token(get_jwt_identity())
    return jsonify(payload), status_code


@bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    """Return the currently authenticated user."""
    payload = auth_service.get_user_profile(get_current_user())
    return jsonify(payload), 200


@bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """Revoke the access token used for this request."""
    payload, status_code = auth_service.revoke_user_tokens(get_current_user())
    return jsonify(payload), status_code


@bp.route("/change-password", methods=["POST"])
@jwt_required()
@validate(ChangePasswordSchema())
def change_password():
    """Change the current user's password after verifying the old one."""
    payload, status_code = auth_service.change_password(
        get_current_user(), validated_data()
    )
    return jsonify(payload), status_code


@bp.route("/check-email", methods=["POST"])
@validate(CheckEmailSchema())
def check_email():
    """Check whether an email is already used inside a company."""
    payload, status_code = auth_service.email_exists(validated_data())
    return jsonify(payload), status_code


@bp.route("/join-code", methods=["GET"])
@jwt_required()
@role_required(ROLE_ADMIN)
def get_join_code():
    """Return self-registration/join-code status for the admin's company."""
    return jsonify(auth_service.get_join_code_status(get_current_user())), 200


@bp.route("/join-code", methods=["POST"])
@jwt_required()
@role_required(ROLE_ADMIN)
def rotate_join_code():
    """Generate a new company join code and enable self-registration."""
    payload, status_code = auth_service.rotate_join_code(get_current_user())
    return jsonify(payload), status_code


@bp.route("/join-code", methods=["DELETE"])
@jwt_required()
@role_required(ROLE_ADMIN)
def disable_join_code():
    """Disable public self-registration for the admin's company."""
    payload, status_code = auth_service.disable_self_registration(get_current_user())
    return jsonify(payload), status_code


__all__ = ["bp"]

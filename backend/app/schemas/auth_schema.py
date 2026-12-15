"""Validation schemas for authentication endpoints."""

from marshmallow import Schema, fields, pre_load, validates_schema
from marshmallow.validate import Length, OneOf, Range
from marshmallow.exceptions import ValidationError

from app.constants import MIN_PASSWORD_LENGTH, ROLES


def _clean_string(value):
    """Strip a string and turn empty optional values into None."""
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


class RegisterSchema(Schema):
    subdomain = fields.String(required=True, validate=Length(min=1, max=50))
    join_code = fields.String(allow_none=True, load_default=None)
    email = fields.Email(required=True)
    password = fields.String(
        required=True,
        validate=Length(min=MIN_PASSWORD_LENGTH, max=128),
    )
    first_name = fields.String(required=True, validate=Length(min=1, max=50))
    last_name = fields.String(required=True, validate=Length(min=1, max=50))
    role = fields.String(load_default="employee", validate=OneOf(ROLES))

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("email", "first_name", "last_name", "subdomain", "join_code"):
            if field in data:
                data[field] = _clean_string(data[field])
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()
        if isinstance(data.get("subdomain"), str):
            data["subdomain"] = data["subdomain"].lower()
        return data


class AdminCreateUserSchema(Schema):
    """Payload for the admin-only user creation endpoint."""

    company_id = fields.Integer(required=True, validate=Range(min=1))
    email = fields.Email(required=True)
    password = fields.String(
        required=True,
        validate=Length(min=MIN_PASSWORD_LENGTH, max=128),
    )
    first_name = fields.String(required=True, validate=Length(min=1, max=50))
    last_name = fields.String(required=True, validate=Length(min=1, max=50))
    role = fields.String(load_default="employee", validate=OneOf(ROLES))

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("email", "first_name", "last_name"):
            if field in data:
                data[field] = _clean_string(data[field])
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()
        return data


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)
    # Optional unless the same email exists in more than one company.
    company_id = fields.Integer(
        allow_none=True, load_default=None, validate=Range(min=1)
    )
    subdomain = fields.String(allow_none=True, load_default=None)

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        email = _clean_string(data.get("email"))
        if email is not None:
            data["email"] = email.lower()
        if "subdomain" in data:
            data["subdomain"] = _clean_string(data["subdomain"])
            if isinstance(data["subdomain"], str):
                data["subdomain"] = data["subdomain"].lower()
        return data


class ChangePasswordSchema(Schema):
    current_password = fields.String(required=True)
    new_password = fields.String(
        required=True,
        validate=Length(min=MIN_PASSWORD_LENGTH, max=128),
    )

    @validates_schema
    def passwords_must_differ(self, data, **_kwargs):
        if data.get("new_password") == data.get("current_password"):
            raise ValidationError(
                "New password must be different from current password",
                field_name="new_password",
            )


class CheckEmailSchema(Schema):
    email = fields.Email(required=True)
    subdomain = fields.String(required=True, validate=Length(min=1, max=50))

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        email = _clean_string(data.get("email"))
        if email is not None:
            data["email"] = email.lower()
        subdomain = _clean_string(data.get("subdomain"))
        if subdomain is not None:
            data["subdomain"] = subdomain.lower()
        return data


__all__ = [
    "AdminCreateUserSchema",
    "ChangePasswordSchema",
    "CheckEmailSchema",
    "LoginSchema",
    "RegisterSchema",
]

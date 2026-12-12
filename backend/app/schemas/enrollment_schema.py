"""Validation schemas for enrollment endpoints."""

from marshmallow import Schema, fields, validate


class EnrollSchema(Schema):
    course_id = fields.Integer(required=True, validate=validate.Range(min=1))
    user_ids = fields.List(
        fields.Integer(validate=validate.Range(min=1)),
        load_default=list,
    )


__all__ = ["EnrollSchema"]

"""Validation schemas for course endpoints."""

from marshmallow import Schema, fields, pre_load, validates_schema
from marshmallow.exceptions import ValidationError
from marshmallow.validate import Length

from app.schemas.auth_schema import _clean_string


class CourseCreateSchema(Schema):
    title = fields.String(required=True, validate=Length(min=1, max=255))
    description = fields.String(allow_none=True, load_default=None)
    thumbnail_url = fields.String(allow_none=True, load_default=None)
    is_published = fields.Boolean(load_default=False)

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("title", "description", "thumbnail_url"):
            if field in data:
                data[field] = _clean_string(data[field])
        return data


class CourseUpdateSchema(Schema):
    title = fields.String(validate=Length(min=1, max=255))
    description = fields.String(allow_none=True)
    thumbnail_url = fields.String(allow_none=True)
    is_published = fields.Boolean()

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("title", "description", "thumbnail_url"):
            if field in data:
                data[field] = _clean_string(data[field])
        return data

    @validates_schema
    def at_least_one_field(self, data, **_kwargs):
        allowed = {"title", "description", "thumbnail_url", "is_published"}
        if not allowed.intersection(data):
            raise ValidationError("At least one course field is required")


__all__ = ["CourseCreateSchema", "CourseUpdateSchema"]

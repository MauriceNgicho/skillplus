"""Validation schemas for lesson endpoints."""

from marshmallow import Schema, fields, pre_load, validates_schema
from marshmallow.exceptions import ValidationError
from marshmallow.validate import Length, OneOf, Range

from app.constants import CONTENT_TEXT, CONTENT_TYPES
from app.schemas.auth_schema import _clean_string


class LessonCreateSchema(Schema):
    title = fields.String(required=True, validate=Length(min=1, max=255))
    description = fields.String(allow_none=True, load_default=None)
    content_type = fields.String(
        load_default=CONTENT_TEXT,
        validate=OneOf(CONTENT_TYPES),
    )
    content_url = fields.String(allow_none=True, load_default=None)
    duration_minutes = fields.Integer(load_default=0, validate=Range(min=0))

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("title", "description", "content_url"):
            if field in data:
                data[field] = _clean_string(data[field])
        return data


class LessonUpdateSchema(Schema):
    title = fields.String(validate=Length(min=1, max=255))
    description = fields.String(allow_none=True)
    content_type = fields.String(validate=OneOf(CONTENT_TYPES))
    content_url = fields.String(allow_none=True)
    duration_minutes = fields.Integer(validate=Range(min=0))

    @pre_load
    def normalize(self, data, **_kwargs):
        data = dict(data or {})
        for field in ("title", "description", "content_url", "content_type"):
            if field in data:
                data[field] = _clean_string(data[field])
        return data

    @validates_schema
    def at_least_one_field(self, data, **_kwargs):
        allowed = {
            "title",
            "description",
            "content_type",
            "content_url",
            "duration_minutes",
        }
        if not allowed.intersection(data):
            raise ValidationError("At least one lesson field is required")


class ReorderSchema(Schema):
    new_order = fields.Integer(required=True, validate=Range(min=1))


__all__ = ["LessonCreateSchema", "LessonUpdateSchema", "ReorderSchema"]

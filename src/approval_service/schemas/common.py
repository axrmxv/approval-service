"""Shared schema building blocks: camelCase base, response envelope, pagination."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

T = TypeVar("T")


class CamelModel(BaseModel):
    """Base model emitting/accepting camelCase aliases while keeping snake_case.

    Input accepts either the field name or its camelCase alias
    (``populate_by_name=True``); output is serialized by alias.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class ApiResponse(CamelModel, Generic[T]):
    """Envelope for a single-object (or empty) response."""

    success: bool = True
    data: T | None = None
    error: str | None = None


class ErrorResponse(CamelModel):
    """Envelope for an error response."""

    success: bool = False
    data: None = None
    error: str


class PageMeta(CamelModel):
    """Pagination metadata for list responses."""

    total: int
    page: int
    limit: int


class PaginatedResponse(CamelModel, Generic[T]):
    """Envelope for a paginated collection response."""

    success: bool = True
    data: list[T]
    meta: PageMeta
    error: str | None = None

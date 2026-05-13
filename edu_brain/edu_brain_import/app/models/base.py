from datetime import datetime
from sqlalchemy import DateTime, event, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


@event.listens_for(Base, "init", propagate=True)
def _apply_column_defaults(target, args, kwargs):
    """Apply mapped_column(default=...) values at Python instantiation time.

    Without this listener, column ``default`` values only take effect during
    SQL INSERT, so model-attribute-level defaults (e.g. ``status`` defaults to
    ``pending``) would be ``None`` when constructing instances outside of a
    session ― which breaks pure-Python model tests.
    """
    for c in target.__table__.columns:
        if c.default is not None and not c.default.is_server_default and not c.default.is_callable:
            kwargs.setdefault(c.name, c.default.arg)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

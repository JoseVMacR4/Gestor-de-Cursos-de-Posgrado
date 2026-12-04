"""Defino el modelo de las cuentas locales que pueden acceder a la aplicación."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.src.models.base import Base


class User(Base):
    """Represento un usuario local; nunca almaceno su contraseña en texto plano."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("length(trim(username)) > 0", name="ck_users_username_not_empty"),
        CheckConstraint("length(trim(password_hash)) > 0", name="ck_users_password_hash_not_empty"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    recovery_code_hash: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

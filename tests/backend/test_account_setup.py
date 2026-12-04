"""Compruebo la creación protegida de la cuenta administradora inicial."""

from importlib import import_module

import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError

from backend.migrations.runner import apply_migrations
from backend.src.models import Base, User
from backend.src.security.passwords import (
    verify_password,
    verify_recovery_code,
)
from backend.src.services.account_setup import (
    AccountAlreadyExistsError,
    create_initial_account,
)


def test_initial_account_is_created_with_hashed_credentials(engine, session_factory):
    """Creo la cuenta inicial y compruebo que las credenciales quedan protegidas."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        user, recovery_code = create_initial_account(
            session,
            " administrador ",
            "clave-de-ocho",
        )

        stored_user = session.scalar(select(User).where(User.id == user.id))

        assert stored_user.username == "administrador"
        assert stored_user.password_hash != "clave-de-ocho"
        assert verify_password(stored_user.password_hash, "clave-de-ocho")
        assert stored_user.recovery_code_hash != recovery_code
        assert verify_recovery_code(stored_user.recovery_code_hash, recovery_code)
        assert len(recovery_code) >= 40


def test_initial_account_cannot_be_created_twice(engine, session_factory):
    """Impido crear una segunda cuenta administradora."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        create_initial_account(session, "admin", "clave-de-ocho")

        with pytest.raises(AccountAlreadyExistsError):
            create_initial_account(session, "otro-admin", "otra-clave-segura")

        assert len(session.scalars(select(User)).all()) == 1


def test_database_rejects_a_second_user_even_without_the_service(
    engine, session_factory
):
    """Compruebo que SQLite impida una segunda cuenta sin pasar por el servicio."""
    apply_migrations(engine, Base.metadata)

    with session_factory() as session:
        create_initial_account(session, "admin", "clave-de-ocho")

    # Intento insertar directamente otra fila para comprobar la protección de SQLite.
    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.exec_driver_sql(
                """
                INSERT INTO users (
                    username, password_hash, recovery_code_hash,
                    is_active, created_at
                )
                VALUES (
                    'segundo-admin', 'hash-de-prueba', NULL,
                    1, CURRENT_TIMESTAMP
                )
                """
            )


def test_initial_account_rejects_password_shorter_than_eight_characters(
    engine, session_factory
):
    """No creo la cuenta si la contraseña incumple la longitud mínima."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        with pytest.raises(ValueError, match="8 caracteres"):
            create_initial_account(session, "admin", "1234567")

        assert session.scalar(select(User.id)) is None


def test_migration_adds_recovery_hash_and_preserves_existing_user(engine):
    """Añado el campo de recuperación sin perder una cuenta anterior."""
    upgrade = import_module(
        "backend.migrations.0004_add_user_recovery"
    ).upgrade

    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username VARCHAR(100) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                is_active BOOLEAN NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL,
                last_login_at DATETIME
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO users (id, username, password_hash, created_at)
            VALUES (1, 'admin', 'hash-anterior', CURRENT_TIMESTAMP)
            """
        )
        upgrade(connection, Base.metadata)

        columns = {
            column["name"]
            for column in inspect(connection).get_columns("users")
        }
        user = connection.exec_driver_sql(
            "SELECT username, password_hash, recovery_code_hash FROM users WHERE id = 1"
        ).one()

    assert "recovery_code_hash" in columns
    assert user.username == "admin"
    assert user.password_hash == "hash-anterior"
    assert user.recovery_code_hash is None


def test_initial_account_works_after_applying_all_real_migrations(
    engine, session_factory
):
    """Compruebo la creación de la cuenta sobre el esquema real de la aplicación."""
    # Inicio con una base vacía y ejecuto todas las migraciones registradas.
    assert apply_migrations(engine, Base.metadata) == 5

    with session_factory() as session:
        user, recovery_code = create_initial_account(
            session,
            "a" * 100,
            "clave-de-ocho",
        )

        assert user.username == "a" * 100
        assert verify_password(user.password_hash, "clave-de-ocho")
        assert verify_recovery_code(user.recovery_code_hash, recovery_code)
        assert len(session.scalars(select(User)).all()) == 1

    # Verifico que el trigger de cuenta única está instalado en el esquema migrado.
    with engine.connect() as connection:
        trigger = connection.exec_driver_sql(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'trigger' AND name = 'prevent_multiple_users'"
        ).scalar_one_or_none()

    assert trigger == "prevent_multiple_users"


def test_initial_account_rejects_username_longer_than_100_characters(
    engine, session_factory
):
    """Rechazo nombres que superan el límite declarado por el modelo."""
    Base.metadata.create_all(engine)

    with session_factory() as session:
        with pytest.raises(ValueError, match="100 caracteres"):
            create_initial_account(session, "a" * 101, "clave-de-ocho")

        assert session.scalar(select(User.id)) is None

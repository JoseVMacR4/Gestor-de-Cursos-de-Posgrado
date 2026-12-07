"""Compruebo la inicialización anual y la consulta del registro físico."""

from sqlalchemy import func, select

from backend.migrations.runner import apply_migrations
from backend.src.models import Book, Folio, FolioSlot, Volume
from backend.src.services.physical_registry import ensure_current_book, get_physical_registry


def test_initialization_is_idempotent_and_builds_complete_first_volume(engine, session_factory):
    apply_migrations(engine, __import__("backend.src.models", fromlist=["Base"]).Base.metadata)

    with session_factory() as session:
        first = ensure_current_book(session, 2026)
        second = ensure_current_book(session, 2026)

        assert first.id == second.id
        assert session.scalar(select(func.count()).select_from(Book)) == 1
        assert session.scalar(select(func.count()).select_from(Volume)) == 1
        assert session.scalar(select(func.count()).select_from(Folio)) == 200
        assert session.scalar(select(func.count()).select_from(FolioSlot)) == 5000


def test_new_year_creates_a_separate_book_with_first_volume(engine, session_factory):
    from backend.src.models import Base

    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        ensure_current_book(session, 2026)
        next_year = ensure_current_book(session, 2027)

        assert next_year.year == 2027
        assert session.scalar(select(func.count()).select_from(Book)) == 2
        assert session.scalar(select(func.count()).select_from(Volume)) == 2


def test_read_only_registry_returns_physical_hierarchy(engine, session_factory):
    from backend.src.models import Base

    apply_migrations(engine, Base.metadata)
    with session_factory() as session:
        ensure_current_book(session, 2026)
        registry = get_physical_registry(session)

    assert registry[0]["year"] == 2026
    assert len(registry[0]["volumes"][0]["folios"]) == 200
    assert len(registry[0]["volumes"][0]["folios"][0]["positions"]) == 25
    assert registry[0]["volumes"][0]["folios"][0]["positions"][0]["occupied"] is False

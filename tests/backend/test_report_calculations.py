"""Compruebo las reglas de cálculo y el formato del curso académico."""

from decimal import Decimal

from backend.src.services.report_calculations import calculate_credits, is_valid_academic_year


def test_calculate_credits_for_each_complete_thirty_hours():
    assert calculate_credits(Decimal("29.5")) == Decimal("0")
    assert calculate_credits(30) == Decimal("1")
    assert calculate_credits(Decimal("59.5")) == Decimal("1")
    assert calculate_credits(60) == Decimal("2")


def test_academic_year_accepts_one_year_or_two_consecutive_years():
    assert is_valid_academic_year("2025")
    assert is_valid_academic_year("2025")
    assert is_valid_academic_year("2025-2026")
    assert not is_valid_academic_year("2025-2027")
    assert not is_valid_academic_year("Curso 2025-2026")

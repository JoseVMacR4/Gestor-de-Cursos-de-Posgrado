"""Centralizo el cálculo de créditos y la validación del curso académico."""

import re
from decimal import Decimal, ROUND_FLOOR


def calculate_credits(hours: Decimal | int | float | str | None) -> Decimal | None:
    """Otorgo un crédito por cada treinta horas completas impartidas."""
    if hours is None:
        return None
    value = Decimal(str(hours))
    if not value.is_finite() or value < 0:
        return None
    return (value / Decimal("30")).to_integral_value(rounding=ROUND_FLOOR)


def is_valid_academic_year(value: str | None) -> bool:
    """Acepto un año de cuatro cifras o dos años consecutivos separados por guion."""
    if value is None:
        return False
    normalized = value.strip()
    if re.fullmatch(r"[0-9]{4}", normalized):
        return True
    if not re.fullmatch(r"[0-9]{4}-[0-9]{4}", normalized):
        return False
    first, second = normalized.split("-")
    return int(second) == int(first) + 1

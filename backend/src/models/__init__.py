"""Expongo la base declarativa desde el paquete de modelos."""

from backend.src.models.base import Base

# Mantengo explícita la interfaz pública de este paquete.
__all__ = ["Base"]

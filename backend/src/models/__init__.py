"""Expongo la base declarativa y registro todos los modelos del sistema."""

from backend.src.models.base import Base
from backend.src.models.audit_log import AuditLog
from backend.src.models.book import Book
from backend.src.models.folio import Folio
from backend.src.models.folio_entry import FolioEntry
from backend.src.models.folio_slot import FolioSlot
from backend.src.models.report import Report
from backend.src.models.report_approval import ReportApproval
from backend.src.models.report_person import ReportPerson
from backend.src.models.user import User
from backend.src.models.volume import Volume

# Importo todas las entidades para que SQLAlchemy complete Base.metadata.
__all__ = [
    "Base",
    "AuditLog",
    "User",
    "Book",
    "Volume",
    "Folio",
    "FolioSlot",
    "Report",
    "ReportPerson",
    "FolioEntry",
    "ReportApproval",
]

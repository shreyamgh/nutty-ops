from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session, selectinload

from app.database.db import get_db
from app.models.journal_entry import JournalEntry
from app.schemas.journal_schema import (
    JournalEntryCreate,
    JournalEntryResponse,
)
from app.services.finance.journal_posting_service import (
    JournalPostingService,
)


router = APIRouter(
    prefix="/finance/journals",
    tags=["Finance - General Ledger"],
)


@router.get("/health")
def health():
    return {
        "status": "General Ledger module is working"
    }


@router.post(
    "",
    response_model=JournalEntryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_journal_entry(
    payload: JournalEntryCreate,
    db: Session = Depends(get_db),
):
    try:
        service = JournalPostingService(db)

        journal_entry = service.post(payload)

        db.commit()

        return (
            db.query(JournalEntry)
            .options(
                selectinload(JournalEntry.lines)
            )
            .filter(
                JournalEntry.id == journal_entry.id
            )
            .one()
        )

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception:
        db.rollback()
        raise


@router.get(
    "/{journal_entry_id}",
    response_model=JournalEntryResponse,
)
def get_journal_entry(
    journal_entry_id: UUID,
    db: Session = Depends(get_db),
):
    journal_entry = (
        db.query(JournalEntry)
        .options(
            selectinload(JournalEntry.lines)
        )
        .filter(
            JournalEntry.id == journal_entry_id
        )
        .first()
    )

    if journal_entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )

    return journal_entry
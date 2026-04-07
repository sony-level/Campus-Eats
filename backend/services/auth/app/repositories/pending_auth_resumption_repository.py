from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.pending_auth_resumption import PendingAuthResumption


class PendingAuthResumptionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        action_type: str,
        payload: dict[str, Any],
        expires_at: datetime,
        guest_session_id: Optional[UUID] = None,
        supabase_user_id: Optional[UUID] = None,
    ) -> PendingAuthResumption:
        resumption = PendingAuthResumption(
            guest_session_id=guest_session_id,
            supabase_user_id=supabase_user_id,
            action_type=action_type,
            payload=payload,
            status="pending",
            expires_at=expires_at,
        )
        self.db.add(resumption)
        self.db.commit()
        self.db.refresh(resumption)
        return resumption

    def get_pending_by_guest(self, guest_session_id: UUID) -> Optional[PendingAuthResumption]:
        """Get the most recent pending resumption for a guest session."""
        now = datetime.now(timezone.utc)
        return (
            self.db.query(PendingAuthResumption)
            .filter(
                PendingAuthResumption.guest_session_id == guest_session_id,
                PendingAuthResumption.status == "pending",
                PendingAuthResumption.expires_at > now,
            )
            .order_by(PendingAuthResumption.created_at.desc())
            .first()
        )

    def mark_completed(self, resumption_id: UUID) -> None:
        self.db.query(PendingAuthResumption).filter(
            PendingAuthResumption.id == resumption_id
        ).update({"status": "completed", "updated_at": datetime.now(timezone.utc)})
        self.db.commit()

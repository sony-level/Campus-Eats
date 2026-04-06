from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.guest_session import GuestSession


class GuestSessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, guest_session: GuestSession) -> GuestSession:
        self.db.add(guest_session)
        self.db.commit()
        self.db.refresh(guest_session)
        return guest_session

    def get_by_token(self, guest_token: str) -> Optional[GuestSession]:
        return (
            self.db.query(GuestSession)
            .filter(GuestSession.guest_token == guest_token)
            .first()
        )

    def get_by_id(self, session_id: UUID) -> Optional[GuestSession]:
        return self.db.query(GuestSession).filter(GuestSession.id == session_id).first()

    def update_last_seen(self, guest_token: str) -> None:
        self.db.query(GuestSession).filter(
            GuestSession.guest_token == guest_token
        ).update({"last_seen_at": datetime.now(timezone.utc)})
        self.db.commit()

    def delete_expired(self) -> int:
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(GuestSession)
            .filter(GuestSession.expires_at < now)
            .delete()
        )
        self.db.commit()
        return count

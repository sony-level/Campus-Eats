from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.device_session import DeviceSession


class DeviceSessionRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert(
        self,
        supabase_user_id: UUID,
        device_id: Optional[str] = None,
        platform: Optional[str] = None,
    ) -> DeviceSession:
        """Create or update a device session."""
        existing = None
        if device_id:
            existing = (
                self.db.query(DeviceSession)
                .filter(
                    DeviceSession.supabase_user_id == supabase_user_id,
                    DeviceSession.device_id == device_id,
                    DeviceSession.revoked_at.is_(None),
                )
                .first()
            )

        if existing:
            existing.last_seen_at = datetime.now(timezone.utc)
            existing.platform = platform or existing.platform
            self.db.commit()
            self.db.refresh(existing)
            return existing

        session = DeviceSession(
            supabase_user_id=supabase_user_id,
            device_id=device_id,
            platform=platform,
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def revoke_all(self, supabase_user_id: UUID) -> int:
        """Revoke all active device sessions for a user."""
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(DeviceSession)
            .filter(
                DeviceSession.supabase_user_id == supabase_user_id,
                DeviceSession.revoked_at.is_(None),
            )
            .update({"revoked_at": now})
        )
        self.db.commit()
        return count

    def revoke_by_device(self, supabase_user_id: UUID, device_id: str) -> bool:
        """Revoke a specific device session."""
        now = datetime.now(timezone.utc)
        count = (
            self.db.query(DeviceSession)
            .filter(
                DeviceSession.supabase_user_id == supabase_user_id,
                DeviceSession.device_id == device_id,
                DeviceSession.revoked_at.is_(None),
            )
            .update({"revoked_at": now})
        )
        self.db.commit()
        return count > 0

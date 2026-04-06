from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from ..models.auth_attempt_log import AuthAttemptLog


class AuthAttemptLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        identifier: str,
        method: str,
        stage: str,
        status: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        failure_reason: Optional[str] = None,
        supabase_user_id: Optional[UUID] = None,
    ) -> AuthAttemptLog:
        log = AuthAttemptLog(
            identifier=identifier,
            method=method,
            stage=stage,
            status=status,
            ip_address=ip_address,
            user_agent=user_agent,
            failure_reason=failure_reason,
            supabase_user_id=supabase_user_id,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

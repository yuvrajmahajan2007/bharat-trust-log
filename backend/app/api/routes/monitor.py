from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.record import MonitorAlert
from app.models.user import User
from app.services.auth import ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN, require_roles

router = APIRouter(prefix="/monitor", tags=["Monitor"])


class MonitorAlertResponse(BaseModel):
    id: str
    alert_type: str
    affected_target: str
    severity: str
    evidence: str
    detected_at: datetime
    status: str


@router.get("/alerts", response_model=List[MonitorAlertResponse])
def list_monitor_alerts(
    _current_user: User = Depends(require_roles(ROLE_AUDITOR, ROLE_DEPARTMENT_ADMIN)),
    db: Session = Depends(get_db),
) -> List[MonitorAlertResponse]:
    """List saved automatic monitor alerts (restricted to Auditor and Department Admin)."""
    rows = db.query(MonitorAlert).order_by(desc(MonitorAlert.detected_at)).limit(100).all()
    return [
        MonitorAlertResponse(
            id=r.id,
            alert_type=r.alert_type,
            affected_target=r.affected_target,
            severity=r.severity,
            evidence=r.evidence,
            detected_at=r.detected_at,
            status=r.status,
        )
        for r in rows
    ]

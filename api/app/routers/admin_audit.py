from typing import Never

from fastapi import APIRouter

from app.routers._reserved import admin, protected, refuse
from app.routers.contracts import AuditAction

router = APIRouter(prefix="/api", tags=["admin audit"])


@router.get(
    "/admin/audit",
    operation_id="listAdminAudit",
    response_model=list[AuditAction],
    responses=protected,
    dependencies=admin,
)
async def list_admin_audit() -> Never:
    refuse()

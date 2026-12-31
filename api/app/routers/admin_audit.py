from fastapi import APIRouter, Request

from app.admin.audit import AuditAction, history
from app.dependencies import DatabaseSession, settings_for
from app.routers._reserved import admin, protected

router = APIRouter(prefix="/api", tags=["admin audit"])


@router.get(
    "/admin/audit",
    operation_id="listAdminAudit",
    responses=protected,
    dependencies=admin,
)
async def list_admin_audit(
    session: DatabaseSession, request: Request
) -> list[AuditAction]:
    return await history(
        session,
        settings_for(request),
        links=request.headers.get("X-Audit-Links") == "true",
    )

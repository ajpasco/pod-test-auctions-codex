from typing import Any, Never

from fastapi import Depends, HTTPException

from app.dependencies import CurrentUser, current_user, require_csrf
from app.errors import ErrorDetail


async def require_admin(principal: CurrentUser) -> None:
    if not principal.is_admin:
        raise HTTPException(403, "Administrator access required")


private = [Depends(current_user)]
member_write = [Depends(require_csrf)]
admin = [Depends(require_admin)]
admin_write = [Depends(require_admin), Depends(require_csrf)]

unavailable: dict[int | str, dict[str, Any]] = {503: {"model": ErrorDetail}}
protected: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorDetail},
    403: {"model": ErrorDetail},
    **unavailable,
}


def refuse() -> Never:
    raise HTTPException(503, "Feature unavailable")

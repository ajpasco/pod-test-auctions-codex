"""Worker entry points for payments. Activate them in the owning stories."""


async def expire_order(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")


async def reconcile_payment(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")

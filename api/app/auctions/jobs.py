"""Worker entry points for auctions. Activate them in the owning stories."""


async def close_due_auction(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")


async def activate_scheduled_auction(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")

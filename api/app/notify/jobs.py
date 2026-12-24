"""Worker entry points for notify. Activate them in the owning stories."""


async def deliver_notification(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")


async def scan_ending_reminders(_record_id: str) -> None:
    raise NotImplementedError("Feature job unavailable")

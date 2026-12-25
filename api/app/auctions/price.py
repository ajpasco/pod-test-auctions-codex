from datetime import datetime, timedelta

CEILING = 100_000_000


def step(price: int) -> int:
    if price < 1000:
        return 50
    if price < 10000:
        return 100
    return 500 if price < 100000 else 2500


def competitive_price(leader: int, runner: int) -> int:
    return min(leader, runner + step(runner))


def deadline(now: datetime, end: datetime) -> datetime | None:
    if now >= end:
        return None
    return max(end, now + timedelta(seconds=120))

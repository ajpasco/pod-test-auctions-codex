import pytest_asyncio

from app.db.isolation import verify_database


@pytest_asyncio.fixture
async def isolated_database():
    await verify_database()

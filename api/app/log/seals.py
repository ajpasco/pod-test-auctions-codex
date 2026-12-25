import hashlib
import secrets
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.features import bid_seals


async def seal(session: AsyncSession, key: bytes, bid: UUID, maximum: int) -> str:
    salt = secrets.token_bytes(32)
    commitment = hashlib.sha256(str(maximum).encode("ascii") + salt).hexdigest()
    nonce = secrets.token_bytes(12)
    encrypted = nonce + AESGCM(key).encrypt(nonce, salt, bid.bytes)
    await session.execute(
        bid_seals.insert().values(
            bid_id=bid, commitment=commitment, encrypted_salt=encrypted
        )
    )
    return commitment

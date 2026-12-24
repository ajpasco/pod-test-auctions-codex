import hashlib
import hmac
import tempfile
from pathlib import Path
from time import time
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from fastapi import HTTPException

from app.settings import Settings, required, setting

LIMIT = 10_000_000
TYPES = {"image/jpeg": "JPEG", "image/png": "PNG", "image/heic": "HEIF"}
ERROR = "Add 1–8 JPEG, PNG or HEIC photos, up to 10 MB each"


class Storage:
    def __init__(self, settings: Settings):
        self.settings = settings
        if settings.production:
            account = required(setting, "R2_ACCOUNT_ID")
            self.private = required(setting, "R2_BUCKET")
            self.public = required(setting, "R2_PUBLIC_BUCKET")
            self.client = boto3.client(
                "s3",
                endpoint_url=f"https://{account}.r2.cloudflarestorage.com",
                region_name="auto",
                config=Config(
                    signature_version="s3v4", s3={"addressing_style": "path"}
                ),
                aws_access_key_id=required(setting, "R2_ACCESS_KEY_ID"),
                aws_secret_access_key=required(setting, "R2_SECRET_ACCESS_KEY"),
            )
        else:
            self.origin = setting("API_HOST") or "http://127.0.0.1:8000"
            suffix = hashlib.sha256(settings.database_url.encode()).hexdigest()
            self.root = Path(tempfile.gettempdir()) / ("lotline-" + suffix)

    def signature(self, key: str, expires: int) -> str:
        return hmac.digest(
            self.settings.csrf_secret.encode(),
            f"photo:{key}:{expires}".encode(),
            "sha256",
        ).hex()

    def signed(self, key: str, mime: str = "", size: int = 0) -> str:
        if self.settings.production:
            params = {"Bucket": self.private, "Key": key}
            if mime:
                return self.client.generate_presigned_url(
                    "put_object",
                    Params={**params, "ContentType": mime, "ContentLength": size},
                    ExpiresIn=300,
                )
            return self.client.generate_presigned_url(
                "get_object", Params=params, ExpiresIn=900
            )
        expires = int(time()) + 900 if not mime else int(time()) + 300
        return f"{self.origin}/api/local-media/{key}?expires={expires}&signature={self.signature(key, expires)}"

    def arrived(self, key: str) -> bool:
        if not self.settings.production:
            return (self.root / key).is_file()
        try:
            self.client.head_object(Bucket=self.private, Key=key)
        except ClientError as error:
            if error.response["Error"]["Code"] in ("NoSuchKey", "404"):
                return False
            raise
        return True

    def load(self, key: str) -> bytes:
        if self.settings.production:
            obj = self.client.get_object(Bucket=self.private, Key=key)
            with obj["Body"] as stream:
                return bytes(stream.read(LIMIT + 1))
        return (self.root / key).read_bytes()

    def save(self, key: str, data: bytes, public: bool = False) -> None:
        if self.settings.production:
            self.client.put_object(
                Bucket=self.public if public else self.private,
                Key=key,
                ContentType="image/webp",
                Body=data,
            )
        else:
            path = self.root / ("public" if public else "") / key
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(data)

    def local(
        self, key: str, expires: int, signature: str, data: bytes | None
    ) -> bytes:
        self.settings.require_local()
        if key.startswith("public/"):
            if data is not None:
                raise HTTPException(403)
        elif expires < time() or not hmac.compare_digest(
            self.signature(key, expires).encode(), signature.encode()
        ):
            raise HTTPException(403)
        if data is not None:
            if len(data) > LIMIT:
                raise HTTPException(413)
            self.save(key, data)
            return b""
        try:
            return self.load(key)
        except FileNotFoundError:
            raise HTTPException(404) from None


def variant(photo: UUID) -> str:
    return f"{photo}.webp"

import hashlib
from pathlib import Path

import pytest

from app import backup
from app.settings import Settings


@pytest.mark.parametrize(
    ("credentials", "query"),
    [
        (":fixture%40pass", ""),
        ("", "&password=fixture%40pass"),
        (":unused", "&password=fixture%40pass"),
    ],
)
def test_pg_dump_keeps_connection_credentials_out_of_arguments(
    monkeypatch, credentials, query
):
    database = (
        f"postgresql://service{credentials}@db.internal/lotline"
        f"?sslmode=require&sslpassword=fixture-tls-secret{query}"
    )
    settings = Settings(
        "production", "https://lots.market.com", database, "a" * 40, "", ""
    )
    configured = {
        "R2_ACCOUNT_ID": "a" * 32,
        "R2_BUCKET": "lotline-backup",
        "R2_BUCKET_READ_TOKEN": "bucket-fixture",
        "R2_ACCESS_KEY_ID": "access-fixture",
        "R2_SECRET_ACCESS_KEY": "secret-fixture",
    }
    monkeypatch.setattr(backup, "setting", configured.get)
    monkeypatch.setattr(backup.shutil, "which", lambda _: "/fixture/pg_dump")

    class Control:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return None

        def get(self, endpoint):
            self.endpoint = endpoint
            return self

        def raise_for_status(self):
            return self

        def json(self):
            result = (
                {"enabled": False}
                if self.endpoint.endswith("/managed")
                else {"domains": []}
            )
            return {"success": True, "result": result}

    dump = b"fixture dump"
    digest = hashlib.sha256(dump).hexdigest()

    class Storage:
        def upload_file(self, path, bucket, key, *, ExtraArgs):
            assert Path(path).read_bytes() == dump
            assert ExtraArgs == {"Metadata": {"sha256": digest}}

        def head_object(self, **kwargs):
            return {"ContentLength": len(dump), "Metadata": {"sha256": digest}}

    monkeypatch.setattr(backup.httpx, "Client", lambda **kwargs: Control())
    monkeypatch.setattr(backup.boto3, "client", lambda *args, **kwargs: Storage())

    def run(args, *, env, **kwargs):
        assert all("fixture-tls-secret" not in arg for arg in args)
        assert all(
            "fixture%40pass" not in arg and "fixture@pass" not in arg for arg in args
        )
        assert all("unused" not in arg for arg in args)
        service = Path(env["PGSERVICEFILE"])
        assert service.stat().st_mode & 0o777 == 0o600
        lines = service.read_text().splitlines()
        assert lines[0] == f"[{env['PGSERVICE']}]"
        assert "host=db.internal" in lines
        assert "dbname=lotline" in lines
        assert "sslmode=require" in lines
        assert "sslpassword=fixture-tls-secret" in lines
        assert "password=fixture@pass" in lines
        Path(args[args.index("--file") + 1]).write_bytes(dump)

    monkeypatch.setattr(backup.subprocess, "run", run)
    assert backup.backup(settings).endswith(".dump")

import pytest

from app.backup import BackupError, confirm_private, confirm_upload


@pytest.mark.parametrize(
    ("managed", "domains"),
    [
        ({"success": False}, {"success": True, "result": {"domains": []}}),
        (
            {"success": True, "result": {"enabled": True}},
            {"success": True, "result": {"domains": []}},
        ),
        (
            {"success": True, "result": {"enabled": False}},
            {"success": True, "result": {"domains": [{"enabled": True}]}},
        ),
        ({"success": True, "result": {"enabled": False}}, {"success": False}),
    ],
)
def test_backup_refuses_public_or_unconfirmed_access(managed, domains):
    with pytest.raises(BackupError):
        confirm_private(managed, domains)


def test_backup_confirms_private_object_and_detects_incomplete_upload():
    confirm_private(
        {"success": True, "result": {"enabled": False}},
        {"success": True, "result": {"domains": []}},
    )
    confirm_upload(
        {"ContentLength": 80, "Metadata": {"sha256": "digest"}}, 80, "digest"
    )
    with pytest.raises(BackupError):
        confirm_upload(
            {"ContentLength": 79, "Metadata": {"sha256": "digest"}}, 80, "digest"
        )
    with pytest.raises(BackupError):
        confirm_upload(
            {"ContentLength": 80, "Metadata": {"sha256": "wrong"}}, 80, "digest"
        )

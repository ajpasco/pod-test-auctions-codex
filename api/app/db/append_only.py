from typing import Literal

AppendOnlyTable = Literal["log_entries", "admin_actions"]


def append_only_trigger(table: AppendOnlyTable) -> str:
    if table not in ("log_entries", "admin_actions"):
        raise ValueError("Invalid append-only table")
    return (
        f"CREATE TRIGGER refuse_mutation BEFORE UPDATE OR DELETE ON {table} "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_append_only_mutation()"
    )

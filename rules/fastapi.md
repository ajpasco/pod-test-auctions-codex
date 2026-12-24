# Rules: FastAPI

Based on FastAPI's Bigger Applications layout and this project's PRD. A reviewer checks each rule against the diff.

## Layers
1. Routers parse input with Pydantic models, call one function in a domain package, and return a response model. They hold no SQL with business conditions beyond filtering by the current user.
2. Auction rules live only in `app/auctions/`. Log building, sealing and revealing live only in `app/log/`.
3. Every write to `bids`, `auctions` or `log_entries` happens in `auctions.bidding.place` or `auctions.closing.close`, in one transaction that holds the auction's row lock.
4. `app/db/` holds models and the engine only, with no business rules.
5. Every Procrastinate task gives the same result when run twice.

## Data
6. Money is whole cents in `BigInteger` columns ending `_cents`. No `Float` or `Numeric` money columns.
7. Auction time checks use the database clock (`auctions.clock.db_now`), never `datetime.now()`.
8. Schema changes only through new Alembic revisions with a working downgrade. Never edit a revision already merged to `main`. Drop a column only in a release after the code stops using it.
9. No code updates or deletes rows in `log_entries` or `admin_actions`.

## Access and settings
10. Every endpoint that reads or changes a user's data depends on `current_user` and filters by it, or sits on the admin router, which depends on `require_admin`.
11. Read environment variables only in `app/settings.py`.
12. Send email only by inserting a notification row. Never call Postmark from a router.

## Async
13. No blocking calls in async endpoints. Database access uses the async session, and image work runs in Procrastinate tasks.

## Errors
14. Catch named exceptions only. Each handler re-raises, returns a defined error response, or reports to Sentry.

## Enforced by CI
- Ruff, `uv run ruff check` with the `S` (security), `B` (bugbear), `ASYNC` and `DTZ` rule sets, and `uv run ruff format --check`.
- mypy in strict mode, `uv run mypy --strict app`.
- pip-audit, `uv run pip-audit`, failing on any package with a known vulnerability.
- An Alembic round trip in CI: upgrade, downgrade and upgrade on a fresh database (rule 8).
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - a model or migration declares a `Float` or `Numeric` column ending `_cents` (rule 6);
  - `datetime.now(` or `datetime.utcnow(` appears in `app/auctions/` (rule 7);
  - `os.environ` or `os.getenv` appears outside `app/settings.py` (rule 11);
  - `postmark` is imported in `app/routers/` (rule 12);
  - `UPDATE log_entries`, `DELETE FROM log_entries`, `UPDATE admin_actions` or `DELETE FROM admin_actions` appears, or `.delete(` is called on `LogEntry` or `AdminAction` (rule 9);
  - a bare `except:` or `except Exception:` appears in `app/` (rule 14).
- A database trigger refuses UPDATE and DELETE on `log_entries` and `admin_actions` (rule 9), and a test checks it.

Reviewers check rules 1 to 5, 10 and 13.

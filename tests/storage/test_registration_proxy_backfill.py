from __future__ import annotations

from contextlib import contextmanager
import threading
from unittest.mock import patch

from core.storage import db_legacy
from core.storage import postgres, records
from tests.support_pg import PostgresTestCase


class _Cursor:
    def __init__(self, rows):
        self.rows = rows
        self.statement = ""
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, statement, params=None):
        self.statement = statement
        self.params = params

    def fetchall(self):
        return self.rows


class _Connection:
    def __init__(self, rows):
        self.cursor_instance = _Cursor(rows)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self.cursor_instance


def test_backfill_reads_only_proxy_fields_and_keeps_idempotent_claims(monkeypatch):
    rows = [
        {
            "id": 7,
            "email": "a@example.test",
            "account_provider": None,
            "account_region": None,
            "proxy_provider": "proxy-a",
            "proxy_region": "us",
        },
        {
            "id": 8,
            "email": "b@example.test",
            "account_provider": "existing",
            "account_region": None,
            "proxy_provider": "proxy-b",
            "proxy_region": "ca",
        },
    ]
    connection = _Connection(rows)
    claims = []

    @contextmanager
    def connect(**_kwargs):
        yield connection

    monkeypatch.setattr(db_legacy.postgres_store, "connect", connect)
    monkeypatch.setattr(
        db_legacy.record_store,
        "claim_row",
        lambda table, account_id, *, changes, guard, guard_params, conn=None: (
            claims.append((table.name, account_id, changes, guard, guard_params)) or True
        ),
    )

    changed = db_legacy.backfill_account_registration_proxy_context()

    assert changed == 2
    assert "JOIN LATERAL" in connection.cursor_instance.statement
    assert "UNION ALL" in connection.cursor_instance.statement
    assert "SELECT *" not in connection.cursor_instance.statement
    assert [item[1] for item in claims] == [7, 7, 8]
    assert claims[0][2]["registration_proxy_provider"] == "proxy-a"
    assert claims[1][2]["registration_proxy_region"] == "US"
    assert claims[2][2]["registration_proxy_region"] == "CA"


def test_backfill_can_process_a_bounded_batch(monkeypatch):
    connection = _Connection([])

    @contextmanager
    def connect(**_kwargs):
        yield connection

    monkeypatch.setattr(db_legacy.postgres_store, "connect", connect)
    assert db_legacy.backfill_account_registration_proxy_context(limit=100) == 0
    assert "AS latest ON TRUE" in connection.cursor_instance.statement
    assert connection.cursor_instance.params == (100,)


def test_backfill_query_and_claims_share_one_deadline(monkeypatch):
    now = [100.0]
    rows = [{
        "id": 7, "email": "budget@example.test", "account_provider": None,
        "account_region": None, "proxy_provider": "proxy-a", "proxy_region": "US",
    }]
    connections, claims = [], []

    @contextmanager
    def connect(**kwargs):
        connection = _Connection(rows)
        connections.append((connection, kwargs))
        yield connection

    def claim(_table, _account_id, *, changes, guard, guard_params, conn=None):
        claims.append((changes, conn))
        now[0] += 1.5
        return True

    monkeypatch.setattr(db_legacy.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(postgres, "connect", connect)
    monkeypatch.setattr(records, "claim_row", claim)
    assert db_legacy.backfill_account_registration_proxy_context(deadline=103.0) == 1
    assert [value[1]["deadline"] for value in connections] == [102.0, 102.0, 103.0]
    assert all(conn is not None for _changes, conn in claims)


def test_backfill_stops_claiming_when_its_total_budget_expires(monkeypatch):
    now = [100.0]
    rows = [{
        "id": 7, "email": "budget@example.test", "account_provider": None,
        "account_region": None, "proxy_provider": "proxy-a", "proxy_region": "US",
    }]
    claims = []

    @contextmanager
    def connect(**_kwargs):
        yield _Connection(rows)

    def claim(_table, _account_id, *, changes, **_kwargs):
        claims.append(changes)
        now[0] = 103.0
        return True

    monkeypatch.setattr(db_legacy.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(postgres, "connect", connect)
    monkeypatch.setattr(records, "claim_row", claim)
    assert db_legacy.backfill_account_registration_proxy_context(deadline=103.0) == 1
    assert len(claims) == 1
    assert claims[0]["registration_proxy_provider"] == "proxy-a"
    assert "registration_proxy_region" not in claims[0]


def test_backfill_cancellation_preserves_completed_claims(monkeypatch):
    cancelled = threading.Event()
    rows = [{
        "id": 7, "email": "cancel@example.test", "account_provider": None,
        "account_region": None, "proxy_provider": "proxy-a", "proxy_region": "US",
    }]
    claims = []

    @contextmanager
    def connect(**_kwargs):
        yield _Connection(rows)

    def claim(_table, _account_id, *, changes, **_kwargs):
        claims.append(changes)
        cancelled.set()
        return True

    monkeypatch.setattr(postgres, "connect", connect)
    monkeypatch.setattr(records, "claim_row", claim)
    assert db_legacy.backfill_account_registration_proxy_context(cancelled=cancelled.is_set) == 1
    assert len(claims) == 1
    assert claims[0]["registration_proxy_provider"] == "proxy-a"


def test_backfill_cancelled_before_query_does_not_borrow_a_connection(monkeypatch):
    @contextmanager
    def connect(**_kwargs):
        raise AssertionError("取消后不应借用数据库连接")
        yield

    monkeypatch.setattr(postgres, "connect", connect)
    assert db_legacy.backfill_account_registration_proxy_context(cancelled=lambda: True) == 0


class RegistrationProxyBackfillBatchTests(PostgresTestCase):
    def setUp(self):
        records.init()

    def test_page_preserves_sql_eligibility_for_historical_proxy_context(self):
        target = records.insert_row(records.ACCOUNTS, {
            "email": "historical-whitespace@example.test",
            "registration_proxy_provider": "existing",
        })
        records.insert_row(records.JOBS, {
            "account_id": target, "proxy_provider": "historical", "proxy_region": "\tUS",
        })

        self.assertEqual(0, db_legacy.backfill_account_registration_proxy_context(limit=2))
        page = db_legacy.backfill_account_registration_proxy_context_page(after_id=None, limit=2)
        self.assertEqual((1, 0, target, True), (page.scanned, page.changed, page.next_after_id, page.exhausted))
        self.assertIsNone(records.get_row(records.ACCOUNTS, target).get("registration_proxy_region"))

    def test_page_advances_past_accounts_without_fillable_proxy_context(self):
        with records.transaction() as conn:
            records.insert_row(records.ACCOUNTS, {"id": -1, "email": "no-history@example.test"}, conn=conn)
            complete = records.insert_row(records.ACCOUNTS, {
                "id": 0,
                "email": "complete@example.test",
                "registration_proxy_provider": "existing",
                "registration_proxy_region": "CA",
            }, conn=conn)
            target = records.insert_row(records.ACCOUNTS, {
                "email": "target@example.test", "registration_proxy_provider": "manual",
            }, conn=conn)
            for job in (
                {"account_id": complete, "proxy_provider": "historical", "proxy_region": "US"},
                {"account_id": target, "proxy_region": "GB"},
                {"email": " TARGET@example.test ", "proxy_provider": "newest", "proxy_region": " de "},
            ):
                records.insert_row(records.JOBS, job, conn=conn)

        first = db_legacy.backfill_account_registration_proxy_context_page(after_id=None, limit=2)
        self.assertEqual((2, 0, complete, False), (first.scanned, first.changed, first.next_after_id, first.exhausted))
        self.assertIsNone(records.get_row(records.ACCOUNTS, target).get("registration_proxy_region"))
        self.assertEqual("CA", records.get_row(records.ACCOUNTS, complete)["registration_proxy_region"])

        second = db_legacy.backfill_account_registration_proxy_context_page(after_id=first.next_after_id, limit=2)
        self.assertEqual((1, 1, target, True), (second.scanned, second.changed, second.next_after_id, second.exhausted))
        account = records.get_row(records.ACCOUNTS, target)
        self.assertEqual("DE", account["registration_proxy_region"])
        self.assertEqual("manual", account["registration_proxy_provider"])

    def test_page_resumes_an_account_interrupted_between_field_claims(self):
        skipped = records.insert_row(records.ACCOUNTS, {"email": "no-history@example.test"})
        target = records.insert_row(records.ACCOUNTS, {"email": "partial@example.test"})
        records.insert_row(records.JOBS, {
            "account_id": target, "proxy_provider": "historical", "proxy_region": "US",
        })
        cancelled = threading.Event()
        claim_row = records.claim_row

        def claim_then_cancel(*args, **kwargs):
            claimed = claim_row(*args, **kwargs)
            cancelled.set()
            return claimed

        with patch.object(records, "claim_row", side_effect=claim_then_cancel):
            partial = db_legacy.backfill_account_registration_proxy_context_page(
                after_id=0, limit=3, cancelled=cancelled.is_set,
            )
        self.assertEqual(
            (1, 1, skipped, False), (partial.scanned, partial.changed, partial.next_after_id, partial.exhausted),
        )
        account = records.get_row(records.ACCOUNTS, target)
        self.assertEqual("historical", account["registration_proxy_provider"])
        self.assertIsNone(account.get("registration_proxy_region"))

        resumed = db_legacy.backfill_account_registration_proxy_context_page(after_id=partial.next_after_id, limit=1)
        self.assertEqual(
            (1, 1, target, False), (resumed.scanned, resumed.changed, resumed.next_after_id, resumed.exhausted),
        )
        account = records.get_row(records.ACCOUNTS, target)
        self.assertEqual("historical", account["registration_proxy_provider"])
        self.assertEqual("US", account["registration_proxy_region"])

        empty = db_legacy.backfill_account_registration_proxy_context_page(after_id=resumed.next_after_id, limit=1)
        self.assertEqual((0, 0, target, True), (empty.scanned, empty.changed, empty.next_after_id, empty.exhausted))

    def test_page_preserves_a_field_filled_after_reading_the_candidates(self):
        target = records.insert_row(records.ACCOUNTS, {"email": "updated@example.test"})
        records.insert_row(records.JOBS, {
            "account_id": target, "proxy_provider": "historical", "proxy_region": "US",
        })
        claim_row = records.claim_row

        def claim_after_manual_update(table, account_id, *, changes, **kwargs):
            if "registration_proxy_provider" in changes:
                records.patch_row(table, account_id, {"registration_proxy_provider": "manual"})
            return claim_row(table, account_id, changes=changes, **kwargs)

        with patch.object(records, "claim_row", side_effect=claim_after_manual_update):
            page = db_legacy.backfill_account_registration_proxy_context_page(after_id=0, limit=2)
        self.assertEqual((1, 1, target, True), (page.scanned, page.changed, page.next_after_id, page.exhausted))
        account = records.get_row(records.ACCOUNTS, target)
        self.assertEqual("manual", account["registration_proxy_provider"])
        self.assertEqual("US", account["registration_proxy_region"])

    def test_account_and_normalized_email_matches_share_one_latest_job(self):
        with records.transaction() as conn:
            first = records.insert_row(records.ACCOUNTS, {
                "email": " FIRST@example.test ",
            }, conn=conn)
            second = records.insert_row(records.ACCOUNTS, {
                "email": "second@example.test",
            }, conn=conn)
            for job in (
                {
                    "email": "older@example.test", "account_id": first,
                    "proxy_provider": "older-id", "proxy_region": "US",
                },
                {
                    "email": "first@Example.Test  ",
                    "proxy_provider": " newest-email ",
                },
                {
                    "email": "first@example.test", "account_id": first,
                    "proxy_provider": " ", "proxy_region": "invalid",
                },
                {
                    "email": "SECOND@example.test",
                    "proxy_provider": "older-email",
                },
                {
                    "email": "different@example.test", "account_id": second,
                    "proxy_region": " ca ",
                },
            ):
                records.insert_row(records.JOBS, job, conn=conn)

        self.assertEqual(2, db_legacy.backfill_account_registration_proxy_context(limit=2))
        first_account = records.get_row(records.ACCOUNTS, first)
        second_account = records.get_row(records.ACCOUNTS, second)
        self.assertEqual("newest-email", first_account["registration_proxy_provider"])
        self.assertIsNone(first_account.get("registration_proxy_region"))
        self.assertIsNone(second_account.get("registration_proxy_provider"))
        self.assertEqual("CA", second_account["registration_proxy_region"])
        self.assertEqual(0, db_legacy.backfill_account_registration_proxy_context(limit=2))

    def test_invalid_regions_do_not_starve_a_later_fillable_account(self):
        with records.transaction() as conn:
            for number in range(101):
                account_id = records.insert_row(records.ACCOUNTS, {
                    "email": f"backfill-{number}@example.test",
                    "registration_proxy_provider": "existing",
                }, conn=conn)
                records.insert_row(records.JOBS, {
                    "email": f"backfill-{number}@example.test",
                    "account_id": account_id, "proxy_provider": "historical",
                    "proxy_region": "invalid" if number < 100 else "US",
                }, conn=conn)
        self.assertEqual(1, db_legacy.backfill_account_registration_proxy_context(limit=100))
        final = records.get_row(records.ACCOUNTS, account_id)
        self.assertEqual("US", final["registration_proxy_region"])
        self.assertEqual("existing", final["registration_proxy_provider"])
        self.assertIsNone(records.get_row(records.ACCOUNTS, 1).get("registration_proxy_region"))

    def test_latest_invalid_region_does_not_fall_back_to_an_older_job(self):
        account_id = records.insert_row(records.ACCOUNTS, {
            "email": "latest@example.test", "registration_proxy_provider": "existing",
        })
        for region in ("US", "invalid"):
            records.insert_row(records.JOBS, {
                "email": "latest@example.test", "account_id": account_id,
                "proxy_provider": "historical", "proxy_region": region,
            })
        self.assertEqual(0, db_legacy.backfill_account_registration_proxy_context(limit=100))
        self.assertIsNone(records.get_row(records.ACCOUNTS, account_id).get("registration_proxy_region"))

    def test_batch_skips_accounts_whose_latest_job_cannot_fill_a_missing_field(self):
        with records.transaction() as conn:
            blocked = records.insert_row(records.ACCOUNTS, {
                "email": "latest-email@example.test", "registration_proxy_provider": "existing",
            }, conn=conn)
            records.insert_row(records.JOBS, {
                "email": "old@example.test", "account_id": blocked,
                "proxy_provider": "old", "proxy_region": "GB",
            }, conn=conn)
            records.insert_row(records.JOBS, {
                "email": " LATEST-EMAIL@example.test ", "proxy_provider": "new", "proxy_region": "invalid",
            }, conn=conn)
            fillable = records.insert_row(records.ACCOUNTS, {
                "email": "fillable-email@example.test", "registration_proxy_provider": "existing",
            }, conn=conn)
            records.insert_row(records.JOBS, {
                "email": " FILLABLE-EMAIL@example.test ", "proxy_region": "de",
            }, conn=conn)

        self.assertEqual(1, db_legacy.backfill_account_registration_proxy_context(limit=1))
        self.assertEqual("DE", records.get_row(records.ACCOUNTS, fillable)["registration_proxy_region"])
        self.assertIsNone(records.get_row(records.ACCOUNTS, blocked).get("registration_proxy_region"))

    def test_backfill_uses_bounded_latest_lookups_on_both_match_paths(self):
        with patch.object(postgres, "connect", return_value=_Connection([])) as connect:
            db_legacy.backfill_account_registration_proxy_context(limit=100)
        statement = connect.return_value.cursor_instance.statement
        self.assertEqual(2, statement.count("ORDER BY job.id DESC"))
        self.assertIn("job.account_id = a.id", statement)
        self.assertIn("LOWER(BTRIM(job.email)) = LOWER(BTRIM(a.email))", statement)
        self.assertEqual(3, statement.count("LIMIT 1"))

from core.storage._common import job_lock


def test_job_lock_is_scoped_by_job_id():
    first = job_lock(101)
    again = job_lock(101)
    other = job_lock(102)

    assert first is again
    assert first is not other


def test_different_jobs_can_hold_locks_at_the_same_time():
    first = job_lock(201)
    other = job_lock(202)

    assert first.acquire(blocking=False) is True
    try:
        assert other.acquire(blocking=False) is True
        other.release()
    finally:
        first.release()

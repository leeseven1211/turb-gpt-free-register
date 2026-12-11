"""保留注册作业进度的原测试节点、排序和 PostgreSQL 夹具。"""

import unittest

from tests.operations.job_progress_events_cases import JobProgressEventCases
from tests.operations.job_progress_control_cases import JobProgressControlCases
from tests.operations.job_progress_retry_submission_cases import JobProgressRetrySubmissionCases
from tests.operations.job_progress_retry_cases import JobProgressRetryCases
from tests.operations.job_progress_email_cases import JobProgressEmailCases
from tests.operations.job_progress_projection_cases import JobProgressProjectionCases
from tests.operations.job_progress_api_cases import JobProgressApiCases
from tests.operations.job_progress_summary_cases import JobProgressSummaryCases
from tests.support_pg import PostgresTestCase


class JobProgressTests(
    JobProgressEventCases,
    JobProgressControlCases,
    JobProgressRetrySubmissionCases,
    JobProgressRetryCases,
    JobProgressEmailCases,
    JobProgressProjectionCases,
    JobProgressApiCases,
    JobProgressSummaryCases,
    PostgresTestCase,
):
    """按职责组合回归用例，继续由同一个测试类提供隔离 schema。"""


if __name__ == "__main__":
    unittest.main()

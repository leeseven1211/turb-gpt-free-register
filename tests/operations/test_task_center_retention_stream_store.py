"""流式归档的事务、证据、分页和并发回归。"""
from tests.operations.support_retention_stream import RetentionStreamFixture
from tests.operations.retention_stream_cases import RetentionStreamCases
from tests.operations.retention_evidence_cases import RetentionEvidenceCases
from tests.operations.retention_pagination_cases import RetentionPaginationCases
from tests.operations.retention_races_cases import RetentionRacesCases


class TaskCenterRetentionStreamStoreTests(RetentionStreamCases, RetentionEvidenceCases, RetentionPaginationCases, RetentionRacesCases, RetentionStreamFixture):
    pass

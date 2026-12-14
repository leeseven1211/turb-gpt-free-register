"""注册主体分页映射统一应用列筛选，保留公开状态和 JSON 搜索字段。"""

from core.storage import admin_repository as repository
from tests.storage_support import record_fixtures
from tests.support_pg import PostgresTestCase


class RegistrationListingMappingTests(PostgresTestCase):
    def test_combined_filters_search_projection_and_total_use_the_same_candidate(self):
        record_fixtures.seed_accounts([])
        matching = record_fixtures.create_registration_job({
            'job_uuid': 'mapped-filter-match', 'email': 'mapped-match@example.test',
            'status': 'request_unknown', 'email_source': 'OUTLOOK', 'batch_id': 'filter-batch',
            'error_message': 'mailbox timeout', 'proxy_provider': 'roxy', 'proxy_region': 'JP',
            'proxy_exit_ip': '198.51.100.17', 'started_at': '2026-12-01T12:00:00+00:00',
            'completed_at': '2026-12-02T12:00:00+00:00', 'created_at': '2026-11-01T12:00:00+00:00',
        })
        record_fixtures.create_registration_job({
            'job_uuid': 'mapped-filter-other', 'email': 'other@example.test',
            'status': 'success', 'email_source': 'icloud_hide', 'batch_id': 'other-batch',
            'proxy_region': 'US', 'started_at': '2026-11-01T12:00:00+00:00',
            'completed_at': '2026-12-04T12:00:00+00:00',
        })
        record_fixtures.create_registration_job({
            'job_uuid': 'mapped-filter-partial', 'email': 'mapped-partial@example.test',
            'status': 'request_unknown', 'requested_status': 'partial_success',
            'email_source': 'outlook', 'proxy_region': 'JP',
            'started_at': '2026-12-01T12:00:00+00:00', 'completed_at': '2026-12-02T12:00:00+00:00',
        })
        filters = {
            'q': '198.51.100.17', 'id': f'#{matching}', 'email': 'mapped-match',
            'email_source': 'OUTLOOK', 'proxy': 'JP', 'error': 'mailbox',
            'date_from': '2026-12-01', 'date_to': '2026-12-02', 'status': 'failed',
        }
        response = repository.list_jobs(repository.PageRequest(filters=filters), view='table', public_status=True)
        self.assertEqual(1, response['total'])
        self.assertEqual([matching], [row['id'] for row in response['items']])
        self.assertEqual('failed', response['items'][0]['status'])
        for key in ('q', 'proxy', 'error', 'date_from', 'date_to'):
            with self.subTest(filter=key):
                filtered = repository.list_jobs(repository.PageRequest(filters={key: filters[key], 'id': str(matching)}),
                                                view='table', include_facets=False)
                self.assertEqual(1, filtered['total'])
                self.assertEqual([matching], [row['id'] for row in filtered['items']])

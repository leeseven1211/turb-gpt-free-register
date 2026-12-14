"""候选集合搜索、归档及明确粘贴解析。"""
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records, team_candidate_facts as candidate_facts


class CandidateTests(PostgresTestCase):
    def setUp(self):
        from core.storage import records
        from core.storage.teams import repository
        repository.init()
        self.ids = other_records.seed_accounts( [
            {"email": "active@example.test", "password": "test-password"},
            {"email": "archived@example.test", "archived": True},
            {"email": "duplicate@example.test"},
            {"email": "DUPLICATE@example.test"},
        ])

    def test_default_candidates_exclude_archived_but_resolve_keeps_it(self):
        result, resolved = candidate_facts.candidates_and_archived_resolution(self.ids[1])
        self.assertEqual(3, result['total'])
        self.assertEqual(2, resolved["requested_count"])
        self.assertEqual(1, resolved["unique_count"])
        self.assertTrue(resolved["items"][0]["candidates"][0]["account"]["archived"])

    def test_email_multiple_matches_are_ambiguous_and_unknown_auth_is_selectable(self):
        result = candidate_facts.ambiguous_and_missing_resolution()
        self.assertEqual("ambiguous", result["items"][0]["match_status"])
        self.assertEqual(2, len(result["items"][0]["candidates"]))
        self.assertTrue(all(not item["disabled"] for item in result["items"][0]["candidates"]))
        self.assertEqual("not_found", result["items"][1]["match_status"])

    def test_later_imported_account_is_not_unassigned_when_remote_invite_has_its_email(self):
        result = candidate_facts.unassigned_candidates_with_remote_invitation(self.ids[0])
        self.assertNotIn(str(self.ids[1]), [item["account"]["id"] for item in result["items"]])

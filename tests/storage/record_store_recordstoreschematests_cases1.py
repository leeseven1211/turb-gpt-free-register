"""RecordStoreSchemaTests 的分组测试；原测试类保留收集身份和生命周期。"""

from tests.storage_support import record_store_scenario
from tests.storage_support import record_store_row_facts1
from tests.storage_support import record_store_database_facts1


class RecordStoreSchemaTestsCases1:
    def test_promoted_and_jsonb_fields_round_trip_as_one_flat_dict(self):
        acc_id = record_store_row_facts1.promoted_and_jsonb_fields_round_trip_as_one_flat_dict_insert_row_2(
            {
                "email": "a@example.test",
                "plan_check_status": "success",
                "codex_agent_oai_session_id": "s-1",
                "eligible_offer_ids": ["x", "y"],
            }
        )
        row = record_store_row_facts1.promoted_and_jsonb_fields_round_trip_as_one_flat_dict_get_row_3(acc_id)
        self.assertEqual(row["email"], "a@example.test")
        self.assertEqual(row["plan_check_status"], "success")
        self.assertEqual(row["codex_agent_oai_session_id"], "s-1")
        self.assertEqual(row["eligible_offer_ids"], ["x", "y"])
        self.assertEqual(row["id"], acc_id)

    def test_sparse_field_is_not_materialised_as_column(self):
        record_store_row_facts1.sparse_field_is_not_materialised_as_column_insert_row_4(
            {"email": "b@example.test", "some_brand_new_field": 1}
        )
        columns = record_store_scenario.sparse_field_is_not_materialised_as_column_database_2(self.schema)
        self.assertIn("plan_check_status", columns)  # 提升列存在
        self.assertNotIn("some_brand_new_field", columns)  # 新字段不需要 migration

    def test_derived_column_tracks_account_status(self):
        acc_id = record_store_row_facts1.derived_column_tracks_account_status_insert_row_5({"email": "c@example.test"})
        self.assertEqual(record_store_row_facts1.derived_column_tracks_account_status_count_rows_8(), 0)

        record_store_row_facts1.derived_column_tracks_account_status_patch_row_6(
            acc_id, {"account_status": "deactivated"}
        )
        self.assertEqual(record_store_row_facts1.derived_column_tracks_account_status_count_rows_9(), 1)

        # 无关更新不能把派生列连带清掉
        record_store_row_facts1.derived_column_tracks_account_status_patch_row_7(acc_id, {"note": "改个备注"})
        self.assertEqual(record_store_row_facts1.derived_column_tracks_account_status_count_rows_10(), 1)

    def test_generated_account_facets_follow_json_updates(self):
        acc_id = record_store_row_facts1.generated_account_facets_follow_json_updates_insert_row_11(
            {
                "email": "facets@example.test",
                "access_token": "token",
                "extra_json": '{"account_password":"secret"}',
                "totp_secret": "totp",
                "deactivation_mail_detected": True,
            }
        )
        observed_1 = record_store_database_facts1.generated_account_facets_follow_json_updates_facts_1(acc_id)
        self.assertEqual(observed_1, (True, True, True, True))

        record_store_row_facts1.generated_account_facets_follow_json_updates_patch_row_12(
            acc_id, {"access_token": "", "extra_json": "{}", "totp_secret": "", "deactivation_mail_detected": False}
        )
        observed_1 = record_store_scenario.generated_account_facets_follow_json_updates_database_4(acc_id)
        self.assertEqual(observed_1, (False, False, False, False))

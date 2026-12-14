from __future__ import annotations




class EmailChangeProjectionTestsCases1:
    def test_progress_and_request_unknown_error_are_explicit(self):
        from core.operations.errors import classify_task_error
        from core.operations.progress import build_progress_snapshot
        from core.operations.stages import flow_for

        self.assertEqual(
            ["email", "network", "submit_email", "login_password", "email_otp", "complete"],
            [item["key"] for item in flow_for("email_change")],
        )
        snapshot = build_progress_snapshot(
            1,
            2,
            "email_change",
            {"status": "attention_required", "result_summary": {"outcome": "request_unknown"}},
            [{"stage": "verify_email", "event_type": "stage.failed", "detail": {"step_state": "failed"}}],
        )
        self.assertIn("result", [step["id"] for step in snapshot["main_steps"]])
        error = classify_task_error("request_unknown: remote response pending", task_type="email_change")
        # 已按任务类型细分缺失回执，保留原有人工核验动作。
        self.assertEqual("email_change_receipt_missing", error["error_code"])
        self.assertEqual("manual_reconcile", error["next_action"])

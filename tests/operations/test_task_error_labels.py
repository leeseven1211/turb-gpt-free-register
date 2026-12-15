"""错误短语目录覆盖真实分类器登记项；纯源码/纯函数测试，无数据库。"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import unittest

from core.operations.error_labels import (
    CAUSE_CODE_LABELS, CODE_LABELS, FALLBACK_LABEL, label_catalog, label_for_code, short_error_label,
)
from core.operations.errors import TaskErrorCode
from tools.maintenance.generate_task_error_labels import DIAGNOSTIC_TARGET, TARGET, rendered_catalogs

ROOT = Path(__file__).resolve().parents[2]
TABLES = {
    '_DISPLAY_CODES', '_DISPLAY_SUMMARIES', '_CAUSE_DETAILS', '_BUTLER_RECIPIENT_CAUSES',
    '_OTP_PAGE_NETWORK_CAUSES', '_PASSWORD_RECOVERY_STORAGE_CAUSES',
    '_PASSWORD_RECOVERY_WORKFLOW_CAUSES', '_PASSWORD_RECOVERY_UNKNOWN_CAUSES',
    '_DEVICE_REPLAY_CAUSE_DETAILS',
    '_SUB2API_ERROR_DETAILS', '_C2A_ERROR_DETAILS', '_CONCURRENCY_ERROR_DETAILS',
    '_CONCURRENCY_WAIT_REASONS', '_CAUSES', 'ROXY_LOGIN_CAUSES',
}
SOURCES = (
    ROOT / 'core/operations/errors.py',
    *sorted((ROOT / 'core/operations/error_classification').rglob('*.py')),
    ROOT / 'core/accounts/plans/errors.py',
    ROOT / 'core/accounts/liveness/roxy/refresh_errors.py',
)


def classifier_tables():
    for source in SOURCES:
        for node in ast.parse(source.read_text(encoding='utf-8')).body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if isinstance(target, ast.Name) and target.id in TABLES and isinstance(node.value, ast.Dict):
                yield target.id, node.value


class TaskErrorLabelTests(unittest.TestCase):
    def test_every_registered_static_cause_has_an_explicit_short_label(self):
        """新增分类器码却忘记展示映射时失败，不能只靠全局兜底假装覆盖。"""
        known = set()
        for table, node in classifier_tables():
            for key in node.keys:
                if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                    continue
                code = key.value
                if table.startswith('_PASSWORD_RECOVERY_'):
                    code = 'password_recovery_' + code
                known.add(code)
                with self.subTest(table=table, code=code):
                    self.assertTrue(code in CAUSE_CODE_LABELS or code in CODE_LABELS, code)
        self.assertGreater(len(known), 490)

    def test_device_replay_causes_and_display_codes_keep_specific_labels(self):
        generic = {'本地执行异常', FALLBACK_LABEL}
        for table, node in classifier_tables():
            if table != '_DEVICE_REPLAY_CAUSE_DETAILS':
                continue
            for key, value in zip(node.keys, node.values):
                code = ast.literal_eval(key)
                display_code = ast.literal_eval(value)[0]
                with self.subTest(code=code, display_code=display_code):
                    cause_label = label_for_code('cause_code', code)
                    self.assertIsNotNone(cause_label)
                    self.assertNotIn(cause_label, generic)
                    self.assertEqual(cause_label, label_for_code('cause_display_code', display_code))
                    self.assertEqual(cause_label, short_error_label({
                        'cause_code': code, 'cause_display_code': display_code,
                        'source': 'internal',
                    }))
        for info, expected in (
            ({'cause_code': 'registration_snapshot_missing', 'source': 'internal'}, '注册设备快照缺失'),
            ({'cause_display_code': 'SYS-DEVICE-003', 'source': 'internal'}, '注册设备绑定不符'),
            ({'cause_code': 'device_replay_transport_unavailable', 'source': 'internal'}, '设备重放传输不可用'),
        ):
            with self.subTest(info=info):
                self.assertEqual(expected, short_error_label(info))

    def test_stable_enum_and_derived_integration_categories_are_covered(self):
        for code in TaskErrorCode:
            with self.subTest(code=code.value):
                self.assertIsNotNone(label_for_code('code', code.value))
        for table, node in classifier_tables():
            if table not in {'_SUB2API_ERROR_DETAILS', '_C2A_ERROR_DETAILS'}:
                continue
            family = 'sub2api' if table == '_SUB2API_ERROR_DETAILS' else 'c2a'
            for value in node.values:
                category = ast.literal_eval(value)[0]
                with self.subTest(family=family, category=category):
                    self.assertIn(f'external.{family}.{category}', CODE_LABELS)

    def test_every_label_and_dynamic_rule_is_at_most_ten_characters(self):
        catalog = label_catalog()
        values = [catalog['fallback']]
        for field in ('codeLabels', 'causeCodeLabels', 'displayCodeLabels', 'categoryLabels'):
            values.extend(catalog[field].values())
        values.extend(rule['label'] for rule in catalog['rules'])
        for value in values:
            with self.subTest(value=value):
                self.assertTrue(1 <= len(value) <= 10)
                self.assertNotIn('…', value)

    def test_refined_mailbox_evidence_beats_generic_otp_failure(self):
        self.assertEqual('邮箱租约已到期', short_error_label({
            'cause_code': 'email_otp_failed', 'cause_display_code': 'MAIL-BUTLER-V2-EXPIRED',
            'code': 'workflow.verification',
        }))
        self.assertEqual('验证码等待超时', short_error_label({
            'cause_code': 'email_otp_failed', 'cause_display_code': 'MAIL-OTP-002',
            'code': 'workflow.verification',
        }))

    def test_dynamic_transport_http_and_missing_evidence_keep_their_meaning(self):
        fixtures = [
            ({'cause_code': 'oauth_callback_transport_timeout'}, '回调请求超时'),
            ({'cause_code': 'password_sentinel_http_rejected'}, '密码预检请求被拒'),
            ({'cause_code': 'email_otp_failed', 'cause_display_code': 'NET-MAILBOX-006'}, '收件域名解析失败'),
            ({'cause_code': 'mfa_verify_http_error', 'cause_display_code': 'OA-MFA-401'}, '双重验证请求未授权'),
            ({'cause_code': 'registration_receipt_missing'}, '执行回执缺失'),
            ({'cause_code': 'email_otp_failure_diagnostics_missing'}, '失败诊断缺失'),
            ({'code': 'token_http_401'}, '套餐凭据未通过验证'),
            ({'cause_code': 'c2a_update_unconfirmed'}, '凭据更新回执缺失'),
            ({'cause_code': 'request_unknown'}, '请求结果未确认'),
        ]
        for info, expected in fixtures:
            with self.subTest(info=info):
                self.assertEqual(expected, short_error_label(info))

    def test_unknown_text_never_becomes_a_new_diagnosis(self):
        for raw in ('account_deactivated', 'password rejected', 'HTTP 401', '<script>credentials</script>'):
            self.assertEqual(FALLBACK_LABEL, short_error_label({'summary': raw, 'raw': raw}))
        self.assertEqual('邮箱验证异常', short_error_label({'cause_code': 'future_mail_reason', 'category': 'email'}))
        self.assertEqual('账号异常', short_error_label({'source': 'account'}))

    def test_generated_files_match_backend_catalogs(self):
        for path, content in rendered_catalogs().items():
            self.assertEqual(content, path.read_text(encoding='utf-8'), path.name)

    def test_compact_labels_preserve_all_exact_lookups_and_ordered_rules(self):
        errors = json.loads(TARGET.read_text(encoding='utf-8'))
        diagnostic = json.loads(DIAGNOSTIC_TARGET.read_text(encoding='utf-8'))
        source = label_catalog()
        self.assertEqual(source['lookupFields'], errors['lookupFields'])
        self.assertEqual(source['categoryLabels'], errors['categoryLabels'])
        self.assertEqual(source['fallback'], errors['fallback'])
        shared = dict(diagnostic['reasonLabels'])
        shared.update({alias: shared[key] for alias, key in diagnostic['aliases'].items()})
        for name, labels in (
            ('codeOverrides', {**source['codeLabels'], **source['causeCodeLabels']}),
            ('displayOverrides', source['displayCodeLabels']),
        ):
            self.assertEqual({**shared, **labels}, {**shared, **errors[name]})
            self.assertFalse(shared.items() & errors[name].items())

        # 保留规则必须保持相对顺序。被省略的规则只能匹配诊断目录已覆盖的单个键。
        remaining = iter(errors['rules'])
        current = next(remaining, None)
        for rule in source['rules']:
            if rule == current:
                current = next(remaining, None)
                continue
            literal = rule['pattern'][1:-1]
            self.assertEqual('^' + re.escape(literal).replace(r'\-', '-') + '$', rule['pattern'])
            self.assertEqual(shared[literal], rule['label'])
        self.assertIsNone(current)


if __name__ == '__main__':
    unittest.main()

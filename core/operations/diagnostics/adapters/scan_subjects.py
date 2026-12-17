"""巡检受阻主体的有界公开编号样本，不保存邮箱或凭据。"""
from .aggregates import public_id


_BLOCKED_REASONS = {
    "sub2api_credential_identity_mismatch", "local_credential_unreadable", "local_credential_missing",
    "codex_credential_archived", "automatic_login_material_missing",
}


class ScanSubjects:
    def __init__(self):
        self.samples = {}

    def add(self, code, *, account_id, remote_ids):
        account = public_id(account_id)
        if code not in _BLOCKED_REASONS or account is None:
            return False
        if code not in self.samples and len(self.samples) >= 20:
            return False
        samples = self.samples.setdefault(code, [])
        targets = list(dict.fromkeys(value for item in remote_ids if (value := public_id(item))))[:5]
        summary = f"账号 #{account}"
        if targets:
            summary += " · Sub2API " + "、".join(f"#{target}" for target in targets)
        reference = {"kind": "run_result", "summary": summary}
        if reference not in samples and len(samples) < 5:
            samples.append(reference)
        return True

    def for_reason(self, code):
        return self.samples.get(code, [])

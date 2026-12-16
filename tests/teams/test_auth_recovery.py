"""Team 复用账号登录时的身份、恢复和个人会话隔离回归。"""
from tests.teams.auth_recovery_fixture import AuthRecoveryFixture
from tests.teams.auth_recovery_reuse_cases import AuthRecoveryReuseCases
from tests.teams.auth_recovery_identity_cases import AuthRecoveryIdentityCases
from tests.teams.auth_recovery_evidence_cases import AuthRecoveryEvidenceCases


class TeamAuthRecoveryTests(AuthRecoveryReuseCases, AuthRecoveryIdentityCases,
                            AuthRecoveryEvidenceCases, AuthRecoveryFixture):
    pass

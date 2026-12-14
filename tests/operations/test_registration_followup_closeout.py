"""注册补跑收口、事务、历史证据和并发锁回归。"""
from tests.operations.support_registration_followup import RegistrationFollowupFixture
from tests.operations.registration_followup_success_cases import FollowupSuccessCases
from tests.operations.registration_followup_sources_cases import FollowupSourcesCases
from tests.operations.registration_followup_fences_cases import FollowupFencesCases


class RegistrationFollowupCloseoutTests(FollowupSuccessCases, FollowupSourcesCases, FollowupFencesCases, RegistrationFollowupFixture):
    pass

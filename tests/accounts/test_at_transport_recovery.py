"""独立 AT 网络恢复的请求上限、分类边界及共享认证隔离。"""
import unittest

from tests.accounts._at_transport_classification_cases import AtTransportClassificationCases
from tests.accounts._at_transport_retry_cases import AtExistingRetryIntegrationCases
from tests.accounts._at_transport_scope_cases import AtTransportScopeCases


class AtTransportScopeTests(AtTransportScopeCases, unittest.TestCase):
    pass


class AtTransportClassificationTests(AtTransportClassificationCases, unittest.TestCase):
    pass


class AtExistingRetryIntegrationTests(AtExistingRetryIntegrationCases, unittest.TestCase):
    pass


if __name__ == "__main__":
    unittest.main()

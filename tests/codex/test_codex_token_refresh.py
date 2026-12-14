# -*- coding: utf-8 -*-
import unittest

from webui.app import create_app
from tests.support_pg import PostgresTestCase


from tests.codex.codex_token_refresh_metadata_cases import CodexTokenRefreshMetadataCases
from tests.codex.codex_token_refresh_scheduling_cases import CodexTokenRefreshSchedulingCases

class CodexOauthMetadataTests(CodexTokenRefreshMetadataCases, CodexTokenRefreshSchedulingCases, unittest.TestCase):


    pass


from tests.codex.codex_token_refresh_additional_3_cases import CodexTokenRefreshAdditional3Cases

class CodexOauthRefreshApiTests(CodexTokenRefreshAdditional3Cases, PostgresTestCase):
    def setUp(self):
        self.client = create_app(auth_code="test-auth").test_client()
        self.client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"


if __name__ == "__main__":
    unittest.main()

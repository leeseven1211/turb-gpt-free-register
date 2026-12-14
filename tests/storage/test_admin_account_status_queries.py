"""账号搜索、状态与优惠读模型。"""

from tests.storage.admin_repository_support import AdminRepositoryFixture
from tests.storage.admin_account_status_queries_adminaccountstatusquerytests_cases1 import (
    AdminAccountStatusQueryTestsCases1,
)
from tests.storage.admin_account_status_queries_adminaccountstatusquerytests_cases2 import (
    AdminAccountStatusQueryTestsCases2,
)


class AdminAccountStatusQueryTests(
    AdminAccountStatusQueryTestsCases1, AdminAccountStatusQueryTestsCases2, AdminRepositoryFixture
):
    pass

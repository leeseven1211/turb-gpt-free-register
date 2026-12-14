"""Gateway 真实许可、调度容量、延期与配置快照回归。"""
from tests.operations.support_gateway_dispatcher import GatewayDispatcherFixture
from tests.operations.gateway_dispatcher_capacity_cases import DispatcherCapacityCases
from tests.operations.gateway_dispatcher_lifecycle_cases import DispatcherLifecycleCases
from tests.operations.gateway_dispatcher_config_cases import DispatcherConfigCases


class OperationGatewayDispatcherTests(DispatcherCapacityCases, DispatcherLifecycleCases, DispatcherConfigCases, GatewayDispatcherFixture):
    pass

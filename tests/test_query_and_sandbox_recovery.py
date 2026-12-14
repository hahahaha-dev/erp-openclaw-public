import unittest
from types import SimpleNamespace
from unittest.mock import Mock, AsyncMock, patch

from opensandbox.exceptions.sandbox import SandboxApiException
from agent.backends.custom_opensandbox import OpenSandboxBackend
from mcp_server.tools.suppliers_tools import register_supplier_tools
from mcp_server.tools.inventory_tools import register_inventory_tools


class Registry:
    def __init__(self):
        self.tools = {}

    def tool(self, name):
        def register(fn):
            self.tools[name] = fn
            return fn
        return register


class QueryTests(unittest.IsolatedAsyncioTestCase):
    async def test_supplier_can_be_queried_by_id_without_guessing_name(self):
        registry = Registry()
        register_supplier_tools(registry)
        http = SimpleNamespace(get=AsyncMock(return_value=SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {'code': 200, 'data': {'id': 33, 'name': 'NGK supplier'}},
        )))
        ctx = SimpleNamespace(request_context=SimpleNamespace(lifespan_context={'http_client': http}))
        result = await registry.tools['supplier_get'](33, ctx)
        self.assertEqual(result['id'], 33)
        http.get.assert_awaited_once_with('/suppliers/get/33')

    async def test_inventory_returns_actual_quantity_even_if_total_is_incorrect(self):
        registry = Registry()
        register_inventory_tools(registry)
        records = [{'partId': 65, 'currentQuantity': 111, 'safetyStock': 10}]
        http = SimpleNamespace(get=AsyncMock(return_value=SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {'code': 200, 'data': {'total': 0, 'records': records}},
        )))
        ctx = SimpleNamespace(request_context=SimpleNamespace(lifespan_context={'http_client': http}))
        result = await registry.tools['inventory_query'](ctx, part_name='火花塞')
        self.assertEqual(result['records'], records)
        http.get.assert_awaited_once_with('/inventory/page', params={
            'current': 1, 'size': 100, 'partName': '火花塞',
        })


class SandboxRecoveryTests(unittest.TestCase):
    def sandbox(self):
        sandbox = Mock()
        sandbox.commands.run.return_value = SimpleNamespace(
            logs=SimpleNamespace(stdout=[], stderr=[]), error=None, exit_code=0,
        )
        return sandbox

    def test_expired_sandbox_is_replaced_before_command_runs(self):
        expired, fresh = self.sandbox(), self.sandbox()
        expired.renew.side_effect = SandboxApiException('gone', status_code=404)
        replacement = OpenSandboxBackend(sandbox=fresh)
        backend = OpenSandboxBackend(sandbox=expired, recovery_factory=lambda: replacement)
        result = backend.execute('printf hello')
        self.assertEqual(result.exit_code, 0)
        expired.commands.run.assert_not_called()
        fresh.commands.run.assert_called_once()
        self.assertIn('旧沙箱', result.output)

    def test_live_sandbox_lease_is_renewed_and_throttled(self):
        sandbox = self.sandbox()
        backend = OpenSandboxBackend(sandbox=sandbox)
        with patch('agent.backends.custom_opensandbox.monotonic', side_effect=[1000, 1001, 1401]):
            for _ in range(3):
                self.assertEqual(backend.execute('true').exit_code, 0)
        self.assertEqual(sandbox.renew.call_count, 2)

    def test_command_failure_is_not_replayed(self):
        sandbox = self.sandbox()
        sandbox.commands.run.side_effect = SandboxApiException('failed', status_code=500)
        recovery = Mock()
        backend = OpenSandboxBackend(sandbox=sandbox, recovery_factory=recovery)
        self.assertEqual(backend.execute('some-command').exit_code, 1)
        sandbox.commands.run.assert_called_once()
        recovery.assert_not_called()

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from agent.tools.chart_generator import create_generate_chart_tool


class ChartFailureTests(unittest.IsolatedAsyncioTestCase):
    def build(self, invoke):
        remote = SimpleNamespace(name='generate_bar_chart', ainvoke=invoke, args_schema={})
        return create_generate_chart_tool([remote])[0]

    async def test_remote_failure_keeps_agent_running_with_partial_result_notice(self):
        tool = self.build(AsyncMock(side_effect=RuntimeError('connect ECONNREFUSED 127.0.0.1:9')))
        result = await tool.ainvoke({'chart_type': 'bar', 'chart_config': {'data': []}})
        self.assertIn('图表', result)
        self.assertIn('已有', result)
        self.assertIn('未生成', result)

    async def test_slow_chart_is_cancelled_instead_of_blocking_analysis(self):
        async def slow(_):
            await asyncio.Event().wait()
        tool = self.build(slow)
        with patch('agent.tools.chart_generator.CHART_TIMEOUT_SECONDS', 0.01):
            result = await tool.ainvoke({'chart_type': 'bar', 'chart_config': {'data': []}})
        self.assertIn('超时', result)
        self.assertIn('已有', result)

    async def test_successful_chart_is_returned_unchanged(self):
        tool = self.build(AsyncMock(return_value='https://example.com/chart.png'))
        result = await tool.ainvoke({'chart_type': 'bar', 'chart_config': {'data': []}})
        self.assertEqual(result, 'https://example.com/chart.png')

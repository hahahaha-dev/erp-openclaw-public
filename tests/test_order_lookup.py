import copy
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from mcp_server.tools.order_tools import register_order_tools


class Registry:
    def __init__(self):
        self.tools = {}

    def tool(self, name):
        def register(fn):
            self.tools[name] = fn
            return fn
        return register


def response(data, code=200):
    return SimpleNamespace(raise_for_status=lambda: None, json=lambda: {
        'code': code, 'data': data, 'message': 'not found' if code != 200 else 'OK',
    })


ORDER = {
    'id': 184, 'orderNumber': 'PO20261127813', 'totalAmount': 320,
    'status': 1, 'orderTime': '2026-11-27T22:00:00.000',
    'expectedDeliveryDate': '2026-12-04',
    'orderDetail': [{'partId': 65, 'quantity': 10, 'unitPrice': 32}],
}


class OrderLookupTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        registry = Registry()
        register_order_tools(registry)
        self.tools = registry.tools
        self.http = SimpleNamespace(get=AsyncMock(), put=AsyncMock())
        self.ctx = SimpleNamespace(request_context=SimpleNamespace(lifespan_context={'http_client': self.http}))

    async def test_query_by_id_returns_header_and_details(self):
        self.http.get.return_value = response(ORDER)
        result = await self.tools['order_get'](order_id=184, ctx=self.ctx)
        self.assertEqual(result, ORDER)
        self.http.get.assert_awaited_once_with('/orders/get/184')
        self.http.put.assert_not_awaited()

    async def test_query_by_number_uses_exact_match_ignoring_broken_total(self):
        other = {**ORDER, 'id': 185, 'orderNumber': 'PO202611278130'}
        self.http.get.side_effect = [response({'total': 0, 'records': [other, ORDER]}), response(ORDER)]
        result = await self.tools['order_get'](order_number=ORDER['orderNumber'], ctx=self.ctx)
        self.assertEqual(result['id'], 184)
        self.assertEqual(result['expectedDeliveryDate'], '2026-12-04')
        self.assertEqual(self.http.get.await_args_list[-1].args, ('/orders/get/184',))

    async def test_mismatching_id_and_number_is_not_reported_as_success(self):
        self.http.get.return_value = response(ORDER)
        with self.assertRaisesRegex(ValueError, '不匹配'):
            await self.tools['order_get'](order_id=184, order_number='PO-OTHER', ctx=self.ctx)

    async def test_no_exact_number_match_reports_not_found(self):
        self.http.get.return_value = response({'records': [{**ORDER, 'orderNumber': 'PO202611278130'}]})
        with self.assertRaisesRegex(ValueError, '未找到'):
            await self.tools['order_get'](order_number=ORDER['orderNumber'], ctx=self.ctx)

    async def test_query_without_identifier_is_rejected_without_http(self):
        with self.assertRaises(ValueError):
            await self.tools['order_get'](ctx=self.ctx)
        self.http.get.assert_not_awaited()

    async def test_delivery_only_update_keeps_number_time_status_and_details(self):
        original = copy.deepcopy(ORDER)
        self.http.get.return_value = response(original)
        self.http.put.return_value = response({**ORDER, 'expectedDeliveryDate': '2026-12-11'})
        await self.tools['order_update'](order_id=184, expected_delivery_date='2026-12-11', ctx=self.ctx)
        sent = self.http.put.await_args.kwargs['json']
        for field in ('orderNumber', 'orderTime', 'status', 'orderDetail', 'totalAmount'):
            self.assertEqual(sent[field], ORDER[field], field)
        self.assertEqual(sent['expectedDeliveryDate'], '2026-12-11')
        self.assertEqual(original, ORDER)

    async def test_missing_order_cannot_be_updated(self):
        self.http.get.return_value = response(None, code=404)
        self.http.put.return_value = response({})
        result = await self.tools['order_update'](order_id=999999, expected_delivery_date='2026-12-11', ctx=self.ctx)
        self.assertIn('error', result)
        self.http.put.assert_not_awaited()

    async def test_real_java_datetime_format_can_be_sent_back_on_date_only_update(self):
        original = {**copy.deepcopy(ORDER), 'orderTime': '2026-11-27 22:29:37'}
        original['orderDetail'][0].update({'id': 636, 'orderId': 184, 'partDetail': {'id': 65}, 'createTime': '2026-11-27T22:29:37.000'})
        self.http.get.return_value = response(original)
        self.http.put.return_value = response(ORDER)
        await self.tools['order_update'](order_id=184, expected_delivery_date='2026-12-11', ctx=self.ctx)
        sent = self.http.put.await_args.kwargs['json']
        self.assertEqual(sent['orderTime'], '2026-11-27T22:29:37.000')
        self.assertEqual(sent['orderDetail'], ORDER['orderDetail'])
        self.assertEqual(original['orderTime'], '2026-11-27 22:29:37')

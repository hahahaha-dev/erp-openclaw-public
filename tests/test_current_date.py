import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage

from agent.middlewares.current_date import CurrentDateMiddleware, relative_dates
from agent.middleware_config import create_order_middleware


class CurrentDateTests(unittest.TestCase):
    def test_next_friday_uses_next_calendar_week(self):
        dates = relative_dates(datetime(2026, 11, 27, 3, tzinfo=timezone.utc))
        self.assertEqual(dates['今天'], '2026-11-27')
        self.assertEqual(dates['本周五'], '2026-11-27')
        self.assertEqual(dates['下周五'], '2026-12-04')
        self.assertEqual(dates['下下周五'], '2026-12-11')

    def test_next_week_is_not_the_nearest_friday(self):
        dates = relative_dates(datetime(2026, 11, 26, 3, tzinfo=timezone.utc))
        self.assertEqual(dates['本周五'], '2026-11-27')
        self.assertEqual(dates['下周五'], '2026-12-04')

    def test_beijing_midnight_and_week_boundary(self):
        dates = relative_dates(datetime(2026, 11, 29, 16, 30, tzinfo=timezone.utc))
        self.assertEqual(dates['今天'], '2026-11-30')
        self.assertEqual(dates['明天'], '2026-12-01')
        self.assertEqual(dates['后天'], '2026-12-02')
        self.assertEqual(dates['本周五'], '2026-12-04')
        self.assertEqual(dates['下周五'], '2026-12-11')

    def test_year_boundary(self):
        dates = relative_dates(datetime(2026, 12, 31, 3, tzinfo=timezone.utc))
        self.assertEqual(dates['明天'], '2027-01-01')
        self.assertEqual(dates['下周五'], '2027-01-08')

    def test_each_model_call_replaces_the_old_date_notice(self):
        middleware = CurrentDateMiddleware()
        with patch('agent.middlewares.current_date.datetime', wraps=datetime) as clock:
            clock.now.return_value = datetime(2026, 11, 27, 3, tzinfo=timezone.utc)
            first = middleware.before_model({}, None)['messages'][0]
            clock.now.return_value = datetime(2026, 11, 28, 3, tzinfo=timezone.utc)
            second = middleware.before_model({}, None)['messages'][0]
        merged = add_messages([first], [second])
        self.assertEqual(len(merged), 1)
        self.assertIsInstance(merged[0], SystemMessage)
        self.assertIn('2026-11-28', merged[0].content)
        self.assertIn('Asia/Shanghai', merged[0].content)

    def test_order_expert_receives_the_date_middleware(self):
        self.assertTrue(any(isinstance(m, CurrentDateMiddleware) for m in create_order_middleware()))


if __name__ == '__main__':
    unittest.main()

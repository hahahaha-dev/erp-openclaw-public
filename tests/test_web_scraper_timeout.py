import importlib.util
import io
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import requests


SCRIPT = Path(__file__).resolve().parents[1] / 'src/skills/procurement/web-scraper/scrape_page.py'
spec = importlib.util.spec_from_file_location('scraper_timeout_tests_target', SCRIPT)
scraper = importlib.util.module_from_spec(spec)
# 该脚本在沙箱运行；本机测试只覆盖请求失败分支，不执行 HTML 解析。
# BeautifulSoup 仅在成功抓取后需要，避免网络错误测试依赖沙箱的解析包。
try:
    import bs4
except ModuleNotFoundError:
    with patch.dict(sys.modules, {'bs4': Mock()}):
        spec.loader.exec_module(scraper)
else:
    spec.loader.exec_module(scraper)


class WebScraperTimeoutTests(unittest.TestCase):
    def test_unreachable_page_stops_after_first_timeout(self):
        session = Mock()
        session.get.side_effect = requests.ReadTimeout('read timed out')
        with patch.object(scraper.requests, 'Session', return_value=session), patch.object(scraper.time, 'sleep') as sleep:
            result = scraper.fetch_and_convert('http://unavailable.example/product', 'unused.md')
        session.get.assert_called_once_with('http://unavailable.example/product', timeout=(3, 7))
        sleep.assert_not_called()
        self.assertIn('外部页面不可用', result)
        self.assertIn('未获取', result)

    def test_http_error_is_not_retried_or_reported_as_success(self):
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError('404 Not Found')
        session = Mock()
        session.get.return_value = response
        with patch.object(scraper.requests, 'Session', return_value=session), patch.object(scraper.time, 'sleep') as sleep:
            result = scraper.fetch_and_convert('http://unavailable.example/missing', 'unused.md')
        self.assertEqual(session.get.call_count, 1)
        sleep.assert_not_called()
        self.assertIn('外部页面不可用', result)
        self.assertNotIn('抓取成功', result)

    def test_cli_reports_failure_with_nonzero_exit_code(self):
        with patch.object(scraper.sys, 'argv', ['scrape_page.py', '--url', 'http://unavailable.example']), \
                patch.object(scraper, 'fetch_and_convert', return_value='外部页面不可用：未获取报价'), \
                patch.object(scraper.sys, 'stderr', new_callable=io.StringIO) as stderr:
            with self.assertRaises(SystemExit) as raised:
                scraper.main()
        self.assertEqual(raised.exception.code, 1)
        self.assertIn('外部页面不可用', stderr.getvalue())


if __name__ == '__main__':
    unittest.main()

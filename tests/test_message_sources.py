import unittest

from api_view.api.chat import extract_subagent_name


class MessageSourceTests(unittest.TestCase):
    def test_analysis_role_uses_agent_metadata(self):
        self.assertEqual(
            extract_subagent_name(('tools:e72d76af-b80b-f439-f290-69016079c988',), {'lc_agent_name': 'procurement-analyst'}),
            'procurement-analyst',
        )

    def test_order_role_uses_agent_metadata(self):
        self.assertEqual(
            extract_subagent_name(('tools:internal-id',), {'lc_agent_name': 'procurement-order'}),
            'procurement-order',
        )

    def test_unknown_internal_id_is_not_a_display_role(self):
        self.assertEqual(extract_subagent_name(('tools:e72d76af-b80b-f439-f290-69016079c988',)), 'subagent')

    def test_top_level_messages_keep_the_main_role(self):
        self.assertEqual(extract_subagent_name((), {}), 'main')


if __name__ == '__main__':
    unittest.main()

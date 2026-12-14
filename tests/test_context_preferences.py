import unittest
from types import SimpleNamespace
from langgraph.store.memory import InMemoryStore
from agent.middlewares.context_injection import ContextInjectionMiddleware
from api_view.api.chat import public_error_message


class PreferenceInjectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_saved_preference_is_injected_without_a_model_tool_round(self):
        store = InMemoryStore()
        store.put(('alice',), '/alice/preferences.md', {'content': ['preferred_currency: USD', 'preferred_output: table']})
        runtime = SimpleNamespace(context=SimpleNamespace(user_id='alice', username='Alice'), store=store)
        result = await ContextInjectionMiddleware().abefore_agent({}, runtime)
        self.assertIn('preferred_currency: USD', result['messages'][0].content)

    async def test_default_preferences_do_not_leak_another_users_file(self):
        store = InMemoryStore()
        store.put(('bob',), '/bob/preferences.md', {'content': ['private-bob-setting']})
        runtime = SimpleNamespace(context=SimpleNamespace(user_id='alice', username='Alice'), store=store)
        result = await ContextInjectionMiddleware().abefore_agent({}, runtime)
        text = result['messages'][0].content
        self.assertIn('preferred_currency: CNY', text)
        self.assertNotIn('private-bob-setting', text)

    def test_empty_timeout_has_a_clear_message(self):
        self.assertIn('超时', public_error_message(TimeoutError()))

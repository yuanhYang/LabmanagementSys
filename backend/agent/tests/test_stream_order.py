# -*- coding: utf-8 -*-
"""
校验 orchestrator 产出的事件顺序与 plan 数据结构。

说明：前端曾根据「plan 中无 type=tool 步骤」推断「本轮无需调用工具」，与正文/实际 tool 调用矛盾。
后端在「本轮将调用工具」时 yield 的 plan 的 steps 中应包含 tool 步骤，且顺序须为 plan → tool_call → tool_result。
"""
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase


class _FakeUser:
    """最小用户对象，避免触发 ORM；权限由 can_use_tool patch 接管。"""

    is_authenticated = True
    is_superuser = True


class StreamOrderTests(SimpleTestCase):
    databases = []  # 本测试不访问数据库

    @patch('agent.orchestrator.execute_tool')
    @patch('agent.orchestrator.match_tool_for_message', return_value=None)
    @patch('agent.orchestrator.LLMClient')
    @patch('agent.orchestrator.get_allowed_tools_for_user')
    @patch('agent.orchestrator.can_use_tool', return_value=True)
    def test_plan_contains_tool_step_before_tool_call(
        self,
        mock_can,
        mock_allowed,
        mock_llm_cls,
        mock_match,
        mock_exec,
    ):
        """首轮决定调用 get_system_health：第一个 plan 的 steps 须含 tool，且先于 tool_call / tool_result。"""
        mock_allowed.return_value = ['get_system_health']
        mock_exec.return_value = {'status': 'ok'}
        mock_llm = MagicMock()
        mock_llm_cls.return_value = mock_llm
        mock_llm.decide_tool_call.side_effect = [
            {'name': 'get_system_health', 'arguments': '{}'},
            None,
        ]
        mock_llm.stream_chat.return_value = iter(['答'])

        from agent.orchestrator import stream_response

        events = list(stream_response(user=_FakeUser(), user_message='celery 状态如何'))
        ev_names = [e.get('event') for e in events]

        idx_first_plan = next(i for i, e in enumerate(events) if e.get('event') == 'plan')
        idx_tc = next(i for i, e in enumerate(events) if e.get('event') == 'tool_call')
        idx_tr = next(i for i, e in enumerate(events) if e.get('event') == 'tool_result')

        self.assertLess(idx_first_plan, idx_tc)
        self.assertLess(idx_tc, idx_tr)

        plan_data = events[idx_first_plan].get('data') or {}
        steps = plan_data.get('steps') or []
        tool_steps = [s for s in steps if isinstance(s, dict) and s.get('type') == 'tool']
        self.assertEqual(len(tool_steps), 1, msg='首个 plan 应包含本轮工具步骤')
        self.assertEqual(tool_steps[0].get('name'), 'get_system_health')

    @patch('agent.orchestrator.LLMClient')
    @patch('agent.orchestrator.get_allowed_tools_for_user')
    @patch('agent.orchestrator.can_use_tool', return_value=True)
    def test_no_tool_decision_has_no_tool_call(
        self,
        mock_can,
        mock_allowed,
        mock_llm_cls,
    ):
        """模型决定不调用工具：仅 plan + token，不应出现 tool_call。"""
        mock_allowed.return_value = ['get_system_health']
        mock_llm = MagicMock()
        mock_llm_cls.return_value = mock_llm
        mock_llm.decide_tool_call.return_value = None
        mock_llm.stream_chat.return_value = iter(['纯文本答'])

        from agent.orchestrator import stream_response

        events = list(stream_response(user=_FakeUser(), user_message='你好'))
        ev_names = [e.get('event') for e in events]

        self.assertIn('plan', ev_names)
        self.assertIn('token', ev_names)
        self.assertNotIn('tool_call', ev_names)
        self.assertNotIn('tool_result', ev_names)

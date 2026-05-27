import json
import os
import time
from typing import Dict, Iterable, List, Optional

from django.core.serializers.json import DjangoJSONEncoder

from .llm_client import LLMClient
from .policies import can_use_tool, get_allowed_tools_for_user, get_user_role_tags
from .tool_intent import match_tool_for_message
from .tools.registry import execute_tool, list_tool_names, list_tool_schemas
from .skills import build_role_skill

# 蓝图 6.1：单步工具循环；每轮最多一次 tool call，多轮直到模型不再要工具或达到上限
MAX_TOOL_ROUNDS = int(os.getenv('AGENT_MAX_TOOL_ROUNDS', '6'))


def _filter_allowed_tool_schemas(allowed_tools):
    schema_map = {tool['name']: tool for tool in list_tool_schemas()}
    return [schema_map[name] for name in allowed_tools if name in schema_map]


def _yield_runtime(phase: str, text: str) -> Dict:
    return {'event': 'runtime', 'data': {'phase': phase, 'text': text}}


def _build_plan_payload(user_message: str, executed_tool_steps: List[dict], pending_respond_reason: str) -> dict:
    """构造与蓝图 6.3 一致的 plan：已决定的工具步骤 + 收尾 respond 步骤。"""
    steps: List[dict] = []
    for s in executed_tool_steps:
        steps.append(s)
    steps.append({'type': 'respond', 'reason': pending_respond_reason})
    return {'goal': user_message, 'steps': steps}


def stream_response(*, user, user_message: str, conversation_id: Optional[str] = None) -> Iterable[Dict]:
    """
    Agent 事件流：多轮「选择工具 → 执行 → 再选择」直至模型不再调用工具，最后流式生成回答。

    与 Agent蓝图.md 6.1 一致：单步循环、可观测 runtime 阶段、plan 反映真实累积步骤（非固定 2 步）。
    """
    available_tools = list_tool_names()
    allowed_tools = get_allowed_tools_for_user(user, available_tools)
    allowed_tool_schemas = _filter_allowed_tool_schemas(allowed_tools)
    role_tags = get_user_role_tags(user)

    _inbox_tools = [
        t
        for t in (
            'query_messages',
            'query_notifications',
            'count_unread_messages',
            'count_unread_notifications',
        )
        if t in allowed_tools
    ]

    prompt_sections = [
        '你是实验室设备管理系统的AI助手。请使用简洁、准确的中文回答。',
        f'用户可用工具（完整列表，调用时名称须完全一致）: {", ".join(sorted(allowed_tools)) if allowed_tools else "无"}',
        build_role_skill(role_tags=role_tags, allowed_tools=allowed_tools),
    ]
    if _inbox_tools:
        prompt_sections.append(
            f'【重要】用户询问站内信/收件箱/消息列表/通知/未读数量时，你必须从我们提供的工具中选择调用：{", ".join(_inbox_tools)}；'
            '禁止回答称这些工具未启用或不存在（只要它们出现在上文「用户可用工具」列表中）。'
        )
    prompt_sections.append('若可通过工具获取事实，请优先调用工具。')
    prompt_sections.append(
        '若用户一次提出多个独立问题或需要多步查询，你应分多轮各调用一次工具，'
        '在每轮工具返回后根据结果决定下一步；不要试图在一次工具调用里塞入多个无关查询。'
    )
    prompt_sections.append(
        '常见问题→工具选择：'
        '借用记录/是否逾期→get_my_borrow_records；'
        '借用申请进度→get_my_borrow_requests；'
        '全库申请/记录（按权限）→query_borrow_requests、query_borrow_records；'
        '待审批快捷列表→get_pending_borrow_requests；'
        '设备列表→list_accessible_devices；'
        '用户/学生/教师检索→search_users、list_students、list_teachers；'
        '实验室与统计→list_labs、get_dashboard_statistics；'
        '站内信/通知→query_messages、query_notifications、count_unread_messages、count_unread_notifications；'
        '我的身份→get_user_status；系统健康→get_system_health。'
    )
    prompt_sections.append('如果问题需要超出已提供事实，请明确说明信息不足，不要编造。')
    # 云端模型常漏打列表空格或只给首行横杠，此处约束写死，便于前端 markdown-it 解析
    prompt_sections.append(
        '【最终回答 Markdown 规范（必须遵守）】\n'
        '1) 无序列表：每一行必须以半角「- 」开头（横杠后必须有一个空格），禁止写成「-用户」「-设备」等粘连形式。\n'
        '2) 连续并列的多条（权限分类、设备条目、步骤等）必须逐行使用「- 」，不得只有第一行带横杠而后续行裸写。\n'
        '3) 有序列表使用「1. 」「2. 」（数字点号后必须有空格）。\n'
        '4) 列表块内如需分段，仍保持每行以「- 」起始；列表与总结段落之间空一行。\n'
        '5) 不要使用「•」代替横杠；加粗用 **文字**，不要用未闭合符号。\n'
        '6) 在引用工具结果中的名称、型号、实验室等事实时保持与 JSON 一致，不要臆造。'
    )

    messages = [
        {'role': 'system', 'content': '\n'.join(prompt_sections)},
        {'role': 'user', 'content': user_message or '你好'},
    ]
    if conversation_id:
        messages.insert(1, {'role': 'system', 'content': f'conversation_id={conversation_id}'})

    client = LLMClient()

    # 阶段：分析用户请求（与「规划」区分：此处尚未调用模型选工具）
    yield _yield_runtime('analyzing', '运行中：正在分析您的请求…')
    time.sleep(0.02)

    executed_tool_steps: List[dict] = []
    round_idx = 0

    while True:
        # 已达工具轮次上限：不再请求新工具，直接生成回答
        if round_idx >= MAX_TOOL_ROUNDS:
            yield _yield_runtime(
                'limit',
                f'运行中：已达到工具调用上限（{MAX_TOOL_ROUNDS} 次），正在根据已有结果生成回答…',
            )
            time.sleep(0.02)
            final_plan = _build_plan_payload(
                user_message,
                executed_tool_steps,
                '根据已获取的工具结果生成最终回答',
            )
            yield {'event': 'plan', 'data': final_plan}
            time.sleep(0.02)
            yield _yield_runtime('generating', '运行中：正在生成回答…')
            time.sleep(0.02)
            for token in client.stream_chat(messages):
                yield {'event': 'token', 'data': token}
            return

        yield _yield_runtime(
            'selecting_tool',
            '运行中：正在选择工具…'
            if round_idx == 0
            else f'运行中：第 {round_idx + 1} 轮，正在根据已有结果选择下一步工具…',
        )
        time.sleep(0.02)

        decision = None
        # 仅首轮使用确定性意图匹配，避免后续轮次重复套在用户原句上
        if round_idx == 0:
            forced = match_tool_for_message(user_message, allowed_tools)
            if forced:
                tn = forced.get('name')
                if tn and can_use_tool(user, tn):
                    decision = forced

        if decision is None:
            decision = client.decide_tool_call(messages, allowed_tool_schemas)

        if not decision:
            # 模型决定不再调用工具：输出最终 plan（仅 respond 或已有工具 + respond）
            final_plan = _build_plan_payload(
                user_message,
                executed_tool_steps,
                '直接生成回答' if not executed_tool_steps else '根据已获取的工具结果生成最终回答',
            )
            yield {'event': 'plan', 'data': final_plan}
            time.sleep(0.02)
            yield _yield_runtime('generating', '运行中：正在生成回答…')
            time.sleep(0.02)
            for token in client.stream_chat(messages):
                yield {'event': 'token', 'data': token}
            return

        tool_name = decision['name']
        raw_args = decision.get('arguments') or '{}'
        try:
            tool_args = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        except Exception:
            tool_args = {}

        reason = '根据用户问题需要查询或校验事实'
        if len(executed_tool_steps) > 0:
            reason = '基于上一轮工具结果，需要继续查询或补充事实'

        executed_tool_steps.append(
            {
                'type': 'tool',
                'name': tool_name,
                'reason': reason,
            }
        )

        # plan 含当前已决定的全部 tool 步骤 + respond，与真实多轮编排一致（非固定 2 步）
        full_plan = _build_plan_payload(
            user_message,
            executed_tool_steps,
            '根据工具返回结果，继续选择工具或生成最终回答',
        )
        yield {'event': 'plan', 'data': full_plan}
        time.sleep(0.02)

        yield _yield_runtime('preparing_tool', f'运行中：准备调用工具 {tool_name}…')
        time.sleep(0.02)

        yield {'event': 'tool_call', 'data': {'tool': tool_name, 'arguments': tool_args}}

        try:
            if not can_use_tool(user, tool_name):
                raise PermissionError(f'权限不足：不允许调用工具 {tool_name}')
            tool_result = execute_tool(tool_name, user=user, args=tool_args)
            tool_context = {'tool': tool_name, 'ok': True, 'data': tool_result}
        except Exception as exc:
            tool_context = {'tool': tool_name, 'ok': False, 'error': str(exc)}

        yield {'event': 'tool_result', 'data': tool_context}
        yield _yield_runtime('tool_returned', '运行中：工具已返回，正在决定下一步…')
        time.sleep(0.02)

        call_id = f'agent_tool_call_{round_idx + 1}'
        messages.append(
            {
                'role': 'assistant',
                'content': '',
                'tool_calls': [
                    {
                        'id': call_id,
                        'type': 'function',
                        'function': {
                            'name': tool_name,
                            'arguments': json.dumps(tool_args, ensure_ascii=False),
                        },
                    }
                ],
            }
        )
        messages.append(
            {
                'role': 'tool',
                'tool_call_id': call_id,
                'content': json.dumps(tool_context, ensure_ascii=False, cls=DjangoJSONEncoder),
            }
        )

        round_idx += 1

"""
根据用户自然语言在「已允许」的工具中做确定性匹配。

目的：弥补 LLM 在 tool_choice=auto 时常返回「不调用工具」的问题，
尤其是站内信/通知类问题必须与 user_management 的只读接口一致。

规则尽量保守：仅当关键词明确命中时才绕过模型决策；否则仍走 decide_tool_call。
"""

from __future__ import annotations

import json
import unicodedata
from typing import Dict, List, Optional


def match_tool_for_message(user_message: str, allowed_tools: List[str]) -> Optional[Dict]:
    """
    若返回 dict，则格式与 decide_tool_call 一致：{"name": str, "arguments": json 字符串}
    """
    if not user_message or not allowed_tools:
        return None

    # 全角/兼容字符归一化，避免「站内信」等关键词因输入法全角而匹配失败
    msg = unicodedata.normalize('NFKC', user_message.strip())
    allowed = set(allowed_tools)

    # A) 站内信 / 收件箱 / 私信 → 与 GET /messages/ 列表一致
    if any(k in msg for k in ('站内信', '收件箱', '私信', '消息列表', '我的消息')):
        if 'query_messages' in allowed:
            return {'name': 'query_messages', 'arguments': json.dumps({'limit': 20}, ensure_ascii=False)}

    # B) 只问未读条数且语境是「通知/公告」（不含站内信/收件箱，避免与 A 抢）
    if any(k in msg for k in ('未读', '几条', '多少条', '有没有新', '新通知', '新消息')):
        if '站内信' not in msg and '收件箱' not in msg and ('通知' in msg or '公告' in msg):
            if 'count_unread_notifications' in allowed:
                return {'name': 'count_unread_notifications', 'arguments': '{}'}

    # C) 通知 / 公告列表（不含站内信/收件箱语境）
    if any(k in msg for k in ('通知中心', '系统通知', '公告')) or (
        '通知' in msg and '站内信' not in msg and '收件箱' not in msg
    ):
        if 'query_notifications' in allowed:
            return {'name': 'query_notifications', 'arguments': json.dumps({'limit': 20}, ensure_ascii=False)}

    # D) 站内信未读数
    if any(k in msg for k in ('未读', '几条', '多少条', '有没有新')) and any(
        k in msg for k in ('站内信', '收件箱', '私信')
    ):
        if 'count_unread_messages' in allowed:
            return {'name': 'count_unread_messages', 'arguments': '{}'}

    return None

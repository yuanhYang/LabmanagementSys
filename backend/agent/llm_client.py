import os
from typing import Dict, Iterable, List, Optional

from openai import OpenAI


class LLMClient:
    def __init__(self):
        api_key = os.getenv('OPENAI_API_KEY') or os.getenv('BAILIAN_API_KEY')
        base_url = os.getenv('OPENAI_BASE_URL') or os.getenv('BAILIAN_BASE_URL')
        model = os.getenv('OPENAI_MODEL') or os.getenv('BAILIAN_MODEL') or 'qwen-plus'

        if not api_key:
            raise RuntimeError('缺少 OPENAI_API_KEY（或 BAILIAN_API_KEY）环境变量')

        self.model = model
        self.client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
        self.timeout_sec = float(os.getenv('LLM_TIMEOUT_SEC') or '20')

    def _build_tools_payload(self, tool_schemas: List[Dict]) -> List[Dict]:
        return [
            {
                'type': 'function',
                'function': {
                    'name': tool['name'],
                    'description': tool.get('description', ''),
                    'parameters': tool.get('parameters', {'type': 'object', 'properties': {}}),
                },
            }
            for tool in tool_schemas
        ]

    def decide_tool_call(self, messages: List[dict], tool_schemas: List[Dict]) -> Optional[Dict]:
        """
        非流式让模型先决定是否调用工具。
        返回格式：
        {
          "name": "tool_name",
          "arguments": "{...json...}",
          "assistant_message": <raw message obj>
        }
        """
        if not tool_schemas:
            return None

        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self._build_tools_payload(tool_schemas),
                tool_choice='auto',
                stream=False,
                timeout=self.timeout_sec,
            )
        except Exception:
            # 工具决策阶段失败时，不要阻塞整个 SSE 链路；直接回退到“无工具”回答路径。
            return None
        choice = resp.choices[0]
        message = choice.message
        tool_calls = getattr(message, 'tool_calls', None) or []
        if not tool_calls:
            return None
        first = tool_calls[0]
        fn = first.function
        return {
            'name': fn.name,
            'arguments': fn.arguments or '{}',
            'assistant_message': message,
        }

    def stream_chat(self, messages: List[dict], tool_schemas: Optional[List[Dict]] = None) -> Iterable[str]:
        """
        流式输出文本回答。

        注意：如果传入 tool_schemas，部分模型/平台可能会在流式阶段再次触发工具调用，
        进而导致 token 输出为空或出现不一致。当前编排器设计为：
        - 决策阶段（非流式）：允许选择工具
        - 最终回答阶段（流式）：不再开放工具
        """
        payload = {
            'model': self.model,
            'messages': messages,
            'stream': True,
            'timeout': self.timeout_sec,
        }
        if tool_schemas:
            payload['tools'] = self._build_tools_payload(tool_schemas)

        stream = self.client.chat.completions.create(**payload)

        for chunk in stream:
            delta = None
            try:
                delta = chunk.choices[0].delta
            except Exception:
                delta = None
            if not delta:
                continue

            content = getattr(delta, 'content', None)
            if content:
                # 部分平台偶发单次 delta 较长，切段 yield 便于网关/浏览器分段到达，语义仍来自模型原文
                if len(content) <= 24:
                    yield content
                else:
                    step = 16
                    for i in range(0, len(content), step):
                        yield content[i : i + step]

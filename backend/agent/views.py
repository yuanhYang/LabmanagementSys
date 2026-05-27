import json
import time

from asgiref.sync import sync_to_async
from django.core.serializers.json import DjangoJSONEncoder
from django.http import StreamingHttpResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated

from .orchestrator import stream_response
from .serializers import ChatStreamRequestSerializer

# 流式正文由下方 async iterable + _sse_event 直接产出字节流，不经过 DRF 的 Response.render()，
# 因此无需、也不会调用 ServerSentEventRenderer.render()；Content-Type 在 StreamingHttpResponse 上显式指定即可。

# ASGI（uvicorn）根因说明（Django 5.x django.http.response.StreamingHttpResponse.__aiter__）：
# - 若 streaming_content 是「同步」迭代器，async for 会走 except 分支，执行
#   await sync_to_async(list)(self.streaming_content)
# - 即先把整段生成器消费成 list，再逐块发给客户端，浏览器里就会表现为「一次性全部到达」。
# - 解决办法：传入「异步」可迭代对象（__aiter__ 为 async generator），让框架走真流式分支。
_SSE_ITER_DONE = object()


def _sse_event(event: str, data) -> str:
    """
    构造 SSE 帧。注意：单条 data 字段按规范不得含裸换行，否则会破坏以「空行」分帧的边界；
    多行内容需拆成多条 data: 行，前端用换行拼接还原。
    """
    payload = data
    if not isinstance(payload, str):
        payload = json.dumps(payload, ensure_ascii=False, cls=DjangoJSONEncoder)
    payload = payload.replace('\r\n', '\n').replace('\r', '\n')
    if '\n' in payload:
        lines = payload.split('\n')
        head = f'event: {event}\n'
        body = '\n'.join(f'data: {line}' for line in lines)
        return f'{head}{body}\n\n'
    return f'event: {event}\ndata: {payload}\n\n'


def _sync_sse_generator(user, message, conversation_id):
    """
    同步生成器：与编排器步调一致，每 yield 一块即应到达客户端（在 ASGI 下需配合下方异步拉取）。
    """
    try:
        yield _sse_event('runtime', {'phase': 'connected', 'text': '已连接，正在处理…'})
        time.sleep(0.02)
        for item in stream_response(user=user, user_message=message, conversation_id=conversation_id):
            event_name = item.get('event') or 'token'
            yield _sse_event(event_name, item.get('data', ''))
            if event_name == 'token':
                yield ':\n\n'
    except Exception as e:
        yield _sse_event('error', {'ok': False, 'error': str(e)})
    finally:
        yield _sse_event('done', '[DONE]')


class _SyncSsePull:
    """将同步生成器按步拉取，用哨值结束，避免 StopIteration 在 executor 边界行为不一致。"""

    __slots__ = ('_it',)

    def __init__(self, sync_iterator):
        self._it = sync_iterator

    def pull(self):
        try:
            return next(self._it)
        except StopIteration:
            return _SSE_ITER_DONE


async def _async_sse_body(user, message, conversation_id):
    """
    异步迭代：每 await 一步只从同步生成器取一块，避免 Django ASGI 对同步流先 list() 缓冲。
    thread_sensitive=True 与 ORM/同步视图同语义，降低跨线程数据库连接问题。
    """
    puller = _SyncSsePull(_sync_sse_generator(user, message, conversation_id))
    pull = sync_to_async(puller.pull, thread_sensitive=True)
    while True:
        chunk = await pull()
        if chunk is _SSE_ITER_DONE:
            break
        yield chunk


@csrf_exempt
@api_view(['POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def chat_stream(request):
    """SSE chat gateway with strict server-side permission control."""
    serializer = ChatStreamRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    message = serializer.validated_data.get('message', '').strip()
    conversation_id = serializer.validated_data.get('conversation_id', '').strip() or None

    resp = StreamingHttpResponse(
        _async_sse_body(request.user, message, conversation_id),
        content_type='text/event-stream',
    )
    resp['Cache-Control'] = 'no-cache'
    resp['X-Accel-Buffering'] = 'no'
    return resp

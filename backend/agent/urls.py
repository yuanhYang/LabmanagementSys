from django.urls import path

from .views import chat_stream

urlpatterns = [
    path('chat/stream', chat_stream, name='agent-chat-stream'),
    path('chat/stream/', chat_stream, name='agent-chat-stream-slash'),
]

from rest_framework import serializers


class ChatStreamRequestSerializer(serializers.Serializer):
    conversation_id = serializers.CharField(required=False, allow_blank=True, max_length=128)
    message = serializers.CharField(required=True, allow_blank=False, max_length=4000)
    metadata = serializers.DictField(required=False)

"""
站内信 / 通知 只读查询工具。

必须与 user_management.views 中以下逻辑逐条一致，禁止在 Agent 侧扩大可见范围：
- MessageViewSet.get_queryset（/messages 列表）
- NotificationViewSet.get_queryset（/notifications 列表）

权限与 ViewSet 一致：IsAuthenticated + IsNotBanned（在具体工具入口外由 policies.can_use_tool 复用 IsNotBanned）。
"""

from __future__ import annotations

import json
from typing import Any, Dict

from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q

from user_management.models import Message, MessageRead, UserRole
from user_management.serializers import MessageSerializer, NotificationSerializer


def _plain(data: Any) -> Any:
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder, ensure_ascii=False))


def _clamp_limit(limit: int) -> int:
    return max(1, min(int(limit or 20), 100))


def _is_admin_or_teacher(user) -> bool:
    """与 MessageViewSet._is_admin_or_teacher 一致。"""
    if user.is_superuser:
        return True
    user_roles = UserRole.objects.filter(user=user).select_related('role')
    role_names = [user_role.role.name for user_role in user_roles]
    return any(role in ['管理员', '超级管理员', 'admin', '教师', 'teacher'] for role in role_names)


def _is_admin(user) -> bool:
    """与 MessageViewSet._is_admin 一致。"""
    if user.is_superuser:
        return True
    user_roles = UserRole.objects.filter(user=user).select_related('role')
    role_names = [user_role.role.name for user_role in user_roles]
    return any(role in ['管理员', '超级管理员', 'admin'] for role in role_names)


def _get_user_scopes(user) -> list:
    """与 MessageViewSet._get_user_scopes 一致。"""
    scopes = ['all']
    user_roles = UserRole.objects.filter(user=user).select_related('role')
    role_names = [user_role.role.name for user_role in user_roles]
    if '学生' in role_names or 'student' in role_names:
        scopes.append('students')
    elif '教师' in role_names or 'teacher' in role_names:
        scopes.append('teachers')
    elif user.is_superuser or '管理员' in role_names or 'admin' in role_names:
        scopes.append('admins')
    return scopes


def query_messages(
    user,
    *,
    limit: int = 20,
    scope: str = '',
    sent: str = '',
    message_type: str = '',
    exclude_message_type: str = '',
    status: str = '',
) -> Dict[str, Any]:
    """
    对应 GET /messages/ 列表：完全复刻 MessageViewSet.get_queryset。

    查询参数与 API 一致：scope、sent、message_type、exclude_message_type、status。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询站内信')

    is_admin_or_teacher = _is_admin_or_teacher(user)
    scope = (scope or '').strip()
    sent = (sent or '').strip()
    message_type = (message_type or '').strip()
    exclude_message_type = (exclude_message_type or '').strip()
    status = (status or '').strip()

    base_conditions = Q()

    if is_admin_or_teacher:
        is_adm = _is_admin(user)
        if is_adm:
            if scope == 'individual':
                if sent == 'true':
                    base_conditions &= Q(sender=user, scope='individual')
                elif sent == 'false':
                    base_conditions &= Q(recipient=user, scope='individual')
                else:
                    base_conditions &= Q(scope='individual')
            elif scope in ['all', 'students', 'teachers', 'admins']:
                notification_condition = Q(recipient__isnull=True, scope=scope)
                if sent == 'true':
                    personal_condition = Q(scope='individual', sender=user)
                elif sent == 'false':
                    personal_condition = Q(scope='individual', recipient=user)
                else:
                    personal_condition = Q(scope='individual')
                base_conditions &= personal_condition | notification_condition
            else:
                if sent == 'true':
                    base_conditions &= Q(sender=user)
                elif sent == 'false':
                    base_conditions &= Q(recipient=user) | Q(
                        recipient__isnull=True, scope__in=_get_user_scopes(user)
                    )
                else:
                    pass
        else:
            # 教师分支（与视图一致）
            if scope == 'individual':
                if sent == 'true':
                    base_conditions &= Q(sender=user, scope='individual')
                elif sent == 'false':
                    base_conditions &= Q(recipient=user, scope='individual')
                else:
                    received_condition = Q(recipient=user, scope='individual')
                    sent_condition = Q(sender=user, scope='individual')
                    base_conditions &= received_condition | sent_condition
            elif scope in ['all', 'students', 'teachers', 'admins']:
                notification_condition = Q(recipient__isnull=True, scope=scope)
                if sent == 'true':
                    base_conditions &= Q(sender=user)
                elif sent == 'false':
                    base_conditions &= Q(recipient=user, scope='individual') | notification_condition
                else:
                    personal_condition = Q(scope='individual') & (Q(recipient=user) | Q(sender=user))
                    base_conditions &= personal_condition | notification_condition
            else:
                user_scopes = _get_user_scopes(user)
                notification_condition = Q(recipient__isnull=True, scope__in=user_scopes)
                if sent == 'true':
                    base_conditions &= Q(sender=user)
                elif sent == 'false':
                    base_conditions &= Q(recipient=user, scope='individual') | notification_condition
                else:
                    personal_condition = Q(scope='individual') & (Q(recipient=user) | Q(sender=user))
                    base_conditions &= personal_condition | notification_condition
    else:
        # 普通用户（含学生）：与视图 else 分支一致
        if scope == 'individual':
            if sent == 'true':
                base_conditions &= Q(sender=user)
            elif sent == 'false':
                base_conditions &= Q(recipient=user)
            else:
                base_conditions &= Q(recipient=user) | Q(sender=user)
        elif scope in ['all', 'students', 'teachers', 'admins']:
            if sent == 'true':
                personal_condition = Q(sender=user)
            elif sent == 'false':
                personal_condition = Q(recipient=user)
            else:
                personal_condition = Q(recipient=user) | Q(sender=user)
            notification_condition = Q(recipient__isnull=True, scope=scope)
            if sent == 'true':
                base_conditions &= personal_condition
            else:
                base_conditions &= personal_condition | notification_condition
        else:
            if sent == 'true':
                base_conditions &= Q(sender=user)
            elif sent == 'false':
                personal_condition = Q(recipient=user)
                notification_condition = Q(recipient__isnull=True, scope__in=_get_user_scopes(user))
                base_conditions &= personal_condition | notification_condition
            else:
                personal_condition = Q(recipient=user) | Q(sender=user)
                notification_condition = Q(recipient__isnull=True, scope__in=_get_user_scopes(user))
                base_conditions &= personal_condition | notification_condition

    if message_type:
        base_conditions &= Q(message_type=message_type)
    if exclude_message_type:
        base_conditions &= ~Q(message_type=exclude_message_type)
    if status:
        base_conditions &= Q(status=status)

    if not base_conditions:
        queryset = Message.objects.all()
    else:
        queryset = Message.objects.filter(base_conditions)

    if not is_admin_or_teacher:
        queryset = queryset.exclude(status='recalled')

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-created_at')[:lim]
    items = _plain(MessageSerializer(qs, many=True).data)
    return {'items': items, 'count': len(items), 'note': '数据范围与 GET /messages/ 列表一致'}


def _notifications_list_queryset(
    user,
    *,
    notification_type: str = '',
    scope: str = '',
    status: str = '',
    search: str = '',
):
    """与 NotificationViewSet.get_queryset 完全一致（不含 order/limit）。"""
    qs = Message.objects.filter(
        recipient__isnull=True,
        message_type__in=['system_notice', 'reminder', 'announcement', 'maintenance'],
    ).exclude(status='recalled')

    user_scopes = _get_user_scopes(user)
    qs = qs.filter(scope__in=user_scopes)

    notification_type = (notification_type or '').strip()
    if notification_type:
        mapping = {
            'system': 'system_notice',
            'reminder': 'reminder',
            'announcement': 'announcement',
            'maintenance': 'maintenance',
        }
        qs = qs.filter(message_type=mapping.get(notification_type, notification_type))

    scope = (scope or '').strip()
    if scope:
        qs = qs.filter(scope=scope)

    status_filter = (status or '').strip()
    if status_filter:
        qs = qs.filter(status=status_filter)

    search = (search or '').strip()
    if search:
        qs = qs.filter(Q(subject__icontains=search) | Q(content__icontains=search))

    return qs


def query_notifications(
    user,
    *,
    limit: int = 20,
    notification_type: str = '',
    scope: str = '',
    status: str = '',
    search: str = '',
) -> Dict[str, Any]:
    """
    对应 GET /notifications/ 列表：完全复刻 NotificationViewSet.get_queryset。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询通知')

    qs = _notifications_list_queryset(
        user,
        notification_type=notification_type,
        scope=scope,
        status=status,
        search=search,
    )
    lim = _clamp_limit(limit)
    rows = qs.order_by('-created_at')[:lim]
    items = _plain(NotificationSerializer(rows, many=True).data)
    return {'items': items, 'count': len(items), 'note': '数据范围与 GET /notifications/ 列表一致'}


def count_unread_messages(user) -> Dict[str, Any]:
    """
    对应 GET /messages/unread_count/：与 MessageViewSet.unread_count 逻辑一致。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录')

    inbox_unread = Message.objects.filter(
        recipient=user,
        scope='individual',
        status='unread',
    ).exclude(status__in=['recalled', 'archived']).count()

    notification_qs = Message.objects.filter(
        recipient__isnull=True,
        message_type__in=['system_notice', 'reminder', 'announcement', 'maintenance'],
    ).exclude(status__in=['recalled', 'archived'])
    notification_qs = notification_qs.filter(scope__in=_get_user_scopes(user))
    notification_qs = notification_qs.exclude(sender=user)

    read_ids = MessageRead.objects.filter(user=user, message__in=notification_qs).values_list(
        'message_id', flat=True
    )
    notice_unread = notification_qs.exclude(message_id__in=read_ids).count()

    return {'unread_count': int(inbox_unread) + int(notice_unread)}


def count_unread_notifications(user) -> Dict[str, Any]:
    """
    对应 GET /notifications/unread_count/：与 NotificationViewSet.unread_count 一致。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录')

    qs = _notifications_list_queryset(user).exclude(status__in=['archived']).exclude(sender=user)
    read_ids = MessageRead.objects.filter(user=user, message__in=qs).values_list('message_id', flat=True)
    return {'unread_count': qs.exclude(message_id__in=read_ids).count()}

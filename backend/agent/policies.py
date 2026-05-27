from typing import Dict, Set

from django.test import RequestFactory
from rest_framework.request import Request

from user_management.agent_access import get_user_role_tags as resolve_user_role_tags
from user_management.agent_access import is_admin
from user_management.models import Student, Teacher
from user_management.permissions import BorrowPermission


def _user_passes_is_not_banned(user) -> bool:
    """
    与 IsNotBanned.has_permission 语义一致，但不经过 RequestFactory + DRF Request。

    为何曾和 DRF「权限」扯上关系：
    - Agent 侧若为了复用 BorrowPermission、IsNotBanned 等类，有时会伪造一个「最小 Request」
     （RequestFactory().get('/') 再包成 rest_framework.request.Request）去调 has_permission。
    - 真实浏览器请求会经过整串中间件与 DRF 包装；伪造 Request 少了环境，少数权限类若读了
      其它字段就可能返回与线上一致性不佳的结果。
    - query_messages 等工具原先若误判为「无权限」，就不会出现在 allowed_tools 里，
      系统提示里也没有这些工具名，模型就会如实说「当前没有 query_messages」——
      这不是模型任性，而是白名单里确实没有（根因在策略判断，不在 DRF 本身）。

    Agent 权限从哪里来：
    - 不靠「从 DRF 自动继承一整张权限表」，而是本模块显式调用 Django ORM（Student/Teacher 等）、
      UserRole、以及少量与 ViewSet 对齐的 Permission 类逻辑，算出「该用户能用哪些工具名」。
    - 与查数据库、查角色是一类的 server-side 规则，和「前端有没有调 DRF」无关。
    """
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if getattr(user, 'is_superuser', False):
        return True
    # 与 IsNotBanned.has_permission 一致：管理员不因同 user_id 的 Student/Teacher banned 被拒绝工具
    if is_admin(user):
        return True
    uid = getattr(user, 'user_id', None)
    if not uid:
        return True
    try:
        stu = Student.objects.get(student_id=uid)
        if stu.status == 'banned':
            return False
    except Student.DoesNotExist:
        pass
    try:
        tea = Teacher.objects.get(teacher_id=uid)
        if tea.status == 'banned':
            return False
    except Teacher.DoesNotExist:
        pass
    return True


def _drf_request(user):
    """构造最小 DRF Request，用于复用现有 Permission 类的 has_permission 语义。"""
    django_request = RequestFactory().get('/')
    django_request.user = user
    return Request(django_request)


_TOOL_ROLE_POLICY: Dict[str, Set[str]] = {
    # 默认：所有已认证用户都可查看自己的状态。
    'get_user_status': {'admin', 'teacher', 'student'},
    # 系统健康信息更敏感，仅管理员可用。
    'get_system_health': {'admin'},
    'get_my_borrow_requests': {'admin', 'teacher', 'student'},
    'get_my_borrow_records': {'admin', 'teacher', 'student'},
    'get_pending_borrow_requests': {'admin', 'teacher'},
    'list_accessible_devices': {'admin', 'teacher', 'student'},
    # 与 user_management.views 中对应 ViewSet 的 GET / 列表访问范围对齐（只读工具）
    'search_users': {'admin', 'teacher', 'student'},
    'list_students': {'admin', 'teacher', 'student'},
    'list_teachers': {'admin'},
    'list_roles': {'admin'},
    'list_permissions_catalog': {'admin'},
    'list_colleges': {'admin'},
    'list_labs': {'admin', 'teacher', 'student'},
    'list_teacher_lab_links': {'admin'},
    'query_borrow_requests': {'admin', 'teacher', 'student'},
    'list_maintenance_records': {'admin', 'teacher', 'student'},
    'get_dashboard_statistics': {'admin', 'teacher', 'student'},
}


def get_user_role_tags(user) -> Set[str]:
    return resolve_user_role_tags(user)


def can_use_tool(user, tool_name: str) -> bool:
    # MessageViewSet / NotificationViewSet：IsAuthenticated + IsNotBanned
    if tool_name in (
        'query_messages',
        'query_notifications',
        'count_unread_messages',
        'count_unread_notifications',
    ):
        return _user_passes_is_not_banned(user)

    # BorrowRecordViewSet 使用 BorrowPermission，需与 API 一致（可能不是单纯“角色标签”能表达）
    if tool_name == 'query_borrow_records':
        return BorrowPermission().has_permission(_drf_request(user), None)

    allowed_roles = _TOOL_ROLE_POLICY.get(tool_name, set())
    if not allowed_roles:
        return False
    user_roles = get_user_role_tags(user)
    return bool(user_roles.intersection(allowed_roles))


def get_allowed_tools_for_user(user, tool_names):
    return [tool_name for tool_name in tool_names if can_use_tool(user, tool_name)]

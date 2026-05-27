"""
只读「目录/检索」类工具。

设计目标：与 user_management.views 中各类 ViewSet 的 **GET 列表/查询** 语义对齐
（同一套过滤规则），不在此处重复实现业务写操作。

说明：
- 输出经 JSON 安全转换，避免 datetime 等类型在后续 json.dumps 时出错。
- 敏感字段策略：与对应 API 使用的 Serializer 保持一致（不在 Agent 侧额外扩散）。
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q
from django.utils import timezone

from user_management.agent_access import is_admin
from user_management.models import (
    BorrowRecord,
    BorrowRequest,
    College,
    Device,
    Lab,
    MaintenanceRecord,
    Permission,
    Role,
    Student,
    Teacher,
    TeacherLabAssociation,
    User,
    UserRole,
)
from user_management.serializers import (
    BorrowRecordSerializer,
    BorrowRequestSerializer,
    CollegeSerializer,
    LabSerializer,
    MaintenanceRecordSerializer,
    PermissionSerializer,
    RoleSerializer,
    StatisticsSerializer,
    StudentSerializer,
    TeacherSerializer,
    TeacherLabAssociationSerializer,
    UserSerializer,
)


def _plain(data: Any) -> Any:
    """将 DRF / Django 对象树转为可 JSON 序列化的原生 Python 结构。"""
    return json.loads(json.dumps(data, cls=DjangoJSONEncoder, ensure_ascii=False))


def _clamp_limit(limit: int) -> int:
    return max(1, min(int(limit or 20), 100))


def _user_is_admin_or_teacher_role(u) -> bool:
    """与 StudentViewSet / BorrowRecordViewSet 中「管理员或教师」判定一致。"""
    if getattr(u, 'is_superuser', False):
        return True
    return UserRole.objects.filter(
        user=u,
        role__name__in=['管理员', '超级管理员', 'admin', '教师', 'teacher'],
    ).exists()


def search_users(
    user,
    *,
    limit: int = 20,
    search: str = '',
    domain_id: str = '',
) -> Dict[str, Any]:
    """
    对应 UserViewSet 的 list/检索语义（list + retrieve 权限为 IsAuthenticated）。

    - search / domain_id 与 UserViewSet.get_queryset 中逻辑一致；
    - 有 search 时最多返回 20 条（与 list 重写一致）；无 search 时受 limit 约束（Agent 侧 cap 100）。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询用户')

    queryset = User.objects.filter(is_active=True)
    domain_id = (domain_id or '').strip()
    search = (search or '').strip()

    if domain_id:
        queryset = queryset.filter(domain_id=domain_id)

    if search:
        search_conditions = Q()
        search_conditions |= Q(user_id__icontains=search)
        search_conditions |= Q(name__icontains=search)
        search_conditions |= Q(username__icontains=search)

        student_ids = Student.objects.filter(student_id__icontains=search, status='normal').values_list(
            'student_id', flat=True
        )
        if student_ids:
            search_conditions |= Q(user_id__in=list(student_ids))

        teacher_ids = Teacher.objects.filter(teacher_id__icontains=search, status='normal').values_list(
            'teacher_id', flat=True
        )
        if teacher_ids:
            search_conditions |= Q(user_id__in=list(teacher_ids))

        student_names = Student.objects.filter(name__icontains=search, status='normal').values_list('name', flat=True)
        if student_names:
            search_conditions |= Q(name__in=list(student_names))

        teacher_names = Teacher.objects.filter(name__icontains=search, status='normal').values_list('name', flat=True)
        if teacher_names:
            search_conditions |= Q(name__in=list(teacher_names))

        queryset = queryset.filter(search_conditions)
        total_count = queryset.count()
        qs_slice = queryset[:20]
        items = _plain(UserSerializer(qs_slice, many=True).data)
        return {
            'items': items,
            'count': len(items),
            'total_count': total_count,
            'note': '含 search 时与 /users 列表一致：最多返回 20 条，total_count 为命中总数',
        }

    total_count = queryset.count()
    lim = _clamp_limit(limit)
    qs_slice = queryset.order_by('-created_at')[:lim]
    items = _plain(UserSerializer(qs_slice, many=True).data)
    return {'items': items, 'count': len(items), 'total_count': total_count}


def list_students(
    user,
    *,
    limit: int = 20,
    student_id: str = '',
    name: str = '',
    class_no: str = '',
) -> Dict[str, Any]:
    """
    对应 StudentViewSet.list 的数据范围（permission: IsAuthenticated + get_queryset 过滤）。

    - 非管理员/教师：仅能访问本人（student_id == user.user_id）；
    - 管理员/教师：可浏览全部，并支持 student_id / name / class_no 过滤。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询学生')

    queryset = Student.objects.all()

    if not getattr(user, 'is_superuser', False) and not getattr(user, 'is_anonymous', True):
        if not _user_is_admin_or_teacher_role(user):
            queryset = queryset.filter(student_id=user.user_id)

    if getattr(user, 'is_superuser', False) or _user_is_admin_or_teacher_role(user):
        sid = (student_id or '').strip()
        nm = (name or '').strip()
        cno = (class_no or '').strip()
        if sid:
            queryset = queryset.filter(student_id__icontains=sid)
        if nm:
            queryset = queryset.filter(name__icontains=nm)
        if cno:
            queryset = queryset.filter(class_no__icontains=cno)

    lim = _clamp_limit(limit)
    qs = queryset.select_related('college').order_by('-created_at')[:lim]
    items = _plain(StudentSerializer(qs, many=True).data)
    return {'items': items, 'count': len(items)}


def list_teachers(
    user,
    *,
    limit: int = 20,
    search: str = '',
    status: str = '',
) -> Dict[str, Any]:
    """
    对应 TeacherViewSet.list（permission: IsAdminUser）。

    支持 search、status 查询参数，与视图一致。
    """
    if not is_admin(user):
        raise PermissionError('权限不足：仅管理员可查询教师全表（与 /teachers 一致）')

    queryset = Teacher.objects.all()
    search = (search or '').strip()
    status = (status or '').strip()

    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(teacher_id__icontains=search) | Q(position__icontains=search)
        )
    if status:
        queryset = queryset.filter(status=status)

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-created_at')[:lim]
    items = _plain(TeacherSerializer(qs, many=True).data)
    return {'items': items, 'count': len(items)}


def list_roles(user, *, limit: int = 50) -> Dict[str, Any]:
    """对应 RoleViewSet（permission: IsAdminUser）。"""
    if not is_admin(user):
        raise PermissionError('权限不足：仅管理员可查询角色列表')
    lim = max(1, min(int(limit or 50), 200))
    rows = list(Role.objects.all().order_by('-created_at')[:lim])
    return {'items': _plain(RoleSerializer(rows, many=True).data), 'count': len(rows)}


def list_permissions_catalog(user, *, limit: int = 100) -> Dict[str, Any]:
    """对应 PermissionViewSet（permission: IsAdminUser）。"""
    if not is_admin(user):
        raise PermissionError('权限不足：仅管理员可查询权限清单')
    lim = max(1, min(int(limit or 100), 500))
    rows = list(Permission.objects.all().order_by('resource', 'action')[:lim])
    return {'items': _plain(PermissionSerializer(rows, many=True).data), 'count': len(rows)}


def list_colleges(user, *, limit: int = 50, search: str = '') -> Dict[str, Any]:
    """对应 CollegeViewSet.get_queryset（permission: IsAdminUser）。"""
    if not is_admin(user):
        raise PermissionError('权限不足：仅管理员可查询学院列表')
    queryset = College.objects.all()
    search = (search or '').strip()
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(college_id__icontains=search) | Q(description__icontains=search)
        )
    lim = _clamp_limit(limit)
    qs = queryset.order_by('-created_at')[:lim]
    return {'items': _plain(CollegeSerializer(qs, many=True).data), 'count': len(qs)}


def list_labs(user, *, limit: int = 50, search: str = '') -> Dict[str, Any]:
    """对应 LabViewSet（permission: IsAuthenticated）。仅列表过滤，不含写操作。"""
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询实验室')

    queryset = Lab.objects.all()
    search = (search or '').strip()
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search) | Q(location__icontains=search) | Q(principal__icontains=search)
        )
    lim = _clamp_limit(limit)
    qs = queryset.select_related('college').order_by('-created_at')[:lim]
    return {'items': _plain(LabSerializer(qs, many=True).data), 'count': len(qs)}


def list_teacher_lab_links(
    user,
    *,
    limit: int = 50,
    teacher_id: Optional[int] = None,
    lab_id: Optional[int] = None,
) -> Dict[str, Any]:
    """对应 TeacherLabAssociationViewSet.get_queryset（permission: IsAdminUser）。"""
    if not is_admin(user):
        raise PermissionError('权限不足：仅管理员可查询教师-实验室关联')

    queryset = TeacherLabAssociation.objects.select_related('teacher', 'lab').all()
    if teacher_id is not None:
        queryset = queryset.filter(teacher_id=teacher_id)
    if lab_id is not None:
        queryset = queryset.filter(lab_id=lab_id)

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-created_at')[:lim]
    return {'items': _plain(TeacherLabAssociationSerializer(qs, many=True).data), 'count': len(qs)}


def query_borrow_requests(
    user,
    *,
    limit: int = 20,
    status: str = '',
    search: str = '',
) -> Dict[str, Any]:
    """
    对应 BorrowRequestViewSet.get_queryset（permission: IsAuthenticated, IsActiveAndNormal）。

    学生仅本人申请；教师仅指派给本人；管理员全量。
    """
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询借用申请')

    queryset = BorrowRequest.objects.select_related('student', 'device', 'teacher').all()
    user_roles = UserRole.objects.filter(user=user).select_related('role')
    role_names = [ur.role.name for ur in user_roles]

    if '学生' in role_names or 'student' in role_names:
        try:
            stu = Student.objects.get(student_id=user.user_id)
            queryset = queryset.filter(student=stu)
        except Student.DoesNotExist:
            queryset = queryset.none()
    elif '教师' in role_names or 'teacher' in role_names:
        try:
            t_obj = Teacher.objects.get(teacher_id=user.user_id)
            queryset = queryset.filter(teacher=t_obj)
        except Teacher.DoesNotExist:
            queryset = queryset.none()
    # 管理员：不额外收缩 queryset

    st = (status or '').strip()
    if st:
        queryset = queryset.filter(status=st)

    search = (search or '').strip()
    if search:
        q = (
            Q(student__name__icontains=search)
            | Q(student__student_id__icontains=search)
            | Q(device__name__icontains=search)
            | Q(device__model__icontains=search)
            | Q(borrow_time_tag__icontains=search)
        )
        if str(search).isdigit():
            q |= Q(request_id=int(search))
        else:
            q |= Q(request_id__icontains=search)
        queryset = queryset.filter(q)

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-request_date')[:lim]
    return {'items': _plain(BorrowRequestSerializer(qs, many=True).data), 'count': len(qs)}


def query_borrow_records(
    user,
    *,
    limit: int = 20,
    status: str = '',
    student_pk: Optional[int] = None,
    device_pk: Optional[int] = None,
    search: str = '',
) -> Dict[str, Any]:
    """
    对应 BorrowRecordViewSet.get_queryset。

    注意：DRF 层对该 ViewSet 配置了 BorrowPermission —— 须在 policies.can_use_tool 侧同步校验。
    """
    queryset = BorrowRecord.objects.select_related('student', 'device').all()

    if not getattr(user, 'is_superuser', False) and not getattr(user, 'is_anonymous', True):
        if not _user_is_admin_or_teacher_role(user):
            try:
                stu = Student.objects.get(student_id=user.user_id)
                queryset = queryset.filter(student=stu)
            except Student.DoesNotExist:
                queryset = queryset.none()

    st = (status or '').strip()
    if st:
        queryset = queryset.filter(status=st)
    # 与 BorrowRecordViewSet 中 query 参数 student / device 一致：通常为模型主键
    if student_pk is not None:
        queryset = queryset.filter(student_id=int(student_pk))
    if device_pk is not None:
        queryset = queryset.filter(device_id=int(device_pk))
    search = (search or '').strip()
    if search:
        queryset = queryset.filter(
            Q(student__name__icontains=search)
            | Q(student__student_id__icontains=search)
            | Q(device__name__icontains=search)
            | Q(device__model__icontains=search)
        )

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-borrow_date')[:lim]
    return {'items': _plain(BorrowRecordSerializer(qs, many=True).data), 'count': len(qs)}


def list_maintenance_records(
    user,
    *,
    limit: int = 20,
    device_id: str = '',
    personnel: str = '',
) -> Dict[str, Any]:
    """对应 MaintenanceRecordViewSet.get_queryset（permission: IsAuthenticated）。"""
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查询维护记录')

    queryset = MaintenanceRecord.objects.all()
    device_id = (device_id or '').strip()
    personnel = (personnel or '').strip()
    if device_id:
        queryset = queryset.filter(device_id=device_id)
    if personnel:
        queryset = queryset.filter(personnel__icontains=personnel)

    lim = _clamp_limit(limit)
    qs = queryset.order_by('-maintenance_date')[:lim]
    return {'items': _plain(MaintenanceRecordSerializer(qs, many=True).data), 'count': len(qs)}


def get_dashboard_statistics(user) -> Dict[str, Any]:
    """对应 StatisticsViewSet.dashboard（permission: IsAuthenticated）。"""
    if not getattr(user, 'is_authenticated', False):
        raise PermissionError('需要登录后才能查看统计面板数据')

    stats = {
        'total_students': Student.objects.count(),
        'total_devices': Device.objects.count(),
        'total_labs': Lab.objects.count(),
        'borrowed_devices': BorrowRecord.objects.filter(status='borrowed').count(),
        'available_devices': Device.objects.filter(status='available').count(),
        'overdue_borrows': BorrowRecord.objects.filter(
            status='borrowed', expected_return_date__lt=timezone.now()
        ).count(),
        'maintenance_devices': Device.objects.filter(status='maintenance').count(),
    }
    return _plain(StatisticsSerializer(stats).data)

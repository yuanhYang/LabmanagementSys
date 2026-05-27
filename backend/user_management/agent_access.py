from typing import Set

from .models import Student, Teacher, UserRole
from .utils import PermissionManager


ROLE_ALIASES = {
    '管理员': 'admin',
    '超级管理员': 'admin',
    'admin': 'admin',
    '教师': 'teacher',
    'teacher': 'teacher',
    '学生': 'student',
    'student': 'student',
}


def is_admin(user) -> bool:
    if getattr(user, 'is_superuser', False):
        return True
    return any(PermissionManager.user_has_role(user, role_name) for role_name in ['管理员', '超级管理员', 'admin'])


def is_teacher(user) -> bool:
    return any(PermissionManager.user_has_role(user, role_name) for role_name in ['教师', 'teacher'])


def is_teacher_or_admin(user) -> bool:
    return is_admin(user) or is_teacher(user)


def resolve_student(user):
    user_id = getattr(user, 'user_id', None)
    if not user_id:
        return None
    try:
        return Student.objects.get(student_id=user_id)
    except Student.DoesNotExist:
        return None


def resolve_teacher(user):
    user_id = getattr(user, 'user_id', None)
    if not user_id:
        return None
    try:
        return Teacher.objects.get(teacher_id=user_id)
    except Teacher.DoesNotExist:
        return None


def get_user_role_tags(user) -> Set[str]:
    tags: Set[str] = set()
    if getattr(user, 'is_superuser', False):
        tags.add('admin')

    role_names = UserRole.objects.filter(user=user).values_list('role__name', flat=True)
    for role_name in role_names:
        normalized = ROLE_ALIASES.get((role_name or '').strip())
        if normalized:
            tags.add(normalized)

    if resolve_student(user):
        tags.add('student')
    if resolve_teacher(user):
        tags.add('teacher')

    if not tags:
        tags.add('student')
    return tags

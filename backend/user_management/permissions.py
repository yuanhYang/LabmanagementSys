"""
自定义权限类
"""
from rest_framework import permissions
from .models import UserRole, RolePermission


class IsAdminUser(permissions.BasePermission):
    """检查用户是否为管理员"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 检查是否为超级用户
        if request.user.is_superuser:
            return True
        
        # 检查是否有管理员角色
        admin_roles = UserRole.objects.filter(
            user=request.user,
            role__name__in=['管理员', '超级管理员', 'admin']
        ).exists()
        
        return admin_roles


class IsSuperUser(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


class HasResourcePermission(permissions.BasePermission):
    """检查用户是否有特定资源的权限"""
    
    def __init__(self, resource, action):
        self.resource = resource
        self.action = action
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 检查用户是否有特定资源的权限
        user_roles = UserRole.objects.filter(user=request.user)
        role_permissions = RolePermission.objects.filter(
            role__in=[ur.role for ur in user_roles],
            permission__resource=self.resource,
            permission__action=self.action
        ).exists()
        
        return role_permissions


class HasAnyPermission(permissions.BasePermission):
    """检查用户是否有任意一个权限"""
    
    def __init__(self, permissions_list):
        self.permissions_list = permissions_list
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 检查用户是否有任意一个权限
        user_roles = UserRole.objects.filter(user=request.user)
        role_ids = [ur.role.role_id for ur in user_roles]
        
        for resource, action in self.permissions_list:
            has_permission = RolePermission.objects.filter(
                role_id__in=role_ids,
                permission__resource=resource,
                permission__action=action
            ).exists()
            if has_permission:
                return True
        
        return False


class StudentPermission(permissions.BasePermission):
    """学生管理权限"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 检查用户是否有学生管理权限
        user_roles = UserRole.objects.filter(user=request.user)
        role_ids = [ur.role.role_id for ur in user_roles]
        
        # 检查是否有学生相关权限
        student_permissions = [
            ('student', 'read'),
            ('student', 'create'),
            ('student', 'update'),
            ('student', 'delete')
        ]
        
        for resource, action in student_permissions:
            has_permission = RolePermission.objects.filter(
                role_id__in=role_ids,
                permission__resource=resource,
                permission__action=action
            ).exists()
            if has_permission:
                return True
        
        return False


class DevicePermission(permissions.BasePermission):
    """设备管理权限"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 检查用户是否有设备管理权限
        user_roles = UserRole.objects.filter(user=request.user)
        role_ids = [ur.role.role_id for ur in user_roles]
        
        # 检查是否有设备相关权限
        device_permissions = [
            ('device', 'read'),
            ('device', 'create'),
            ('device', 'update'),
            ('device', 'delete')
        ]
        
        for resource, action in device_permissions:
            has_permission = RolePermission.objects.filter(
                role_id__in=role_ids,
                permission__resource=resource,
                permission__action=action
            ).exists()
            if has_permission:
                return True
        
        return False


class BorrowPermission(permissions.BasePermission):
    """借用管理权限"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户拥有所有权限
        if request.user.is_superuser:
            return True
        
        # 检查用户是否有借用管理权限
        user_roles = UserRole.objects.filter(user=request.user)
        role_ids = [ur.role.role_id for ur in user_roles]
        
        # 检查是否有借用相关权限
        borrow_permissions = [
            ('borrow', 'read'),
            ('borrow', 'create'),
            ('borrow', 'update'),
            ('borrow', 'return')
        ]
        
        for resource, action in borrow_permissions:
            has_permission = RolePermission.objects.filter(
                role_id__in=role_ids,
                permission__resource=resource,
                permission__action=action
            ).exists()
            if has_permission:
                return True
        
        return False


class IsOwnerOrAdmin(permissions.BasePermission):
    """检查用户是否为资源所有者或管理员"""
    
    def has_object_permission(self, request, view, obj):
        # 超级用户或管理员可以访问所有资源
        if request.user.is_superuser:
            return True
        
        # 检查是否有管理员角色
        admin_roles = UserRole.objects.filter(
            user=request.user,
            role__name__in=['管理员', '超级管理员', 'admin']
        ).exists()
        
        if admin_roles:
            return True
        
        # 检查是否为资源所有者
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        if hasattr(obj, 'created_by') and obj.created_by == request.user:
            return True
        
        return False


class IsNotFrozenOrBanned(permissions.BasePermission):
    """检查用户是否未被冻结或禁止登录"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户不受状态限制
        if request.user.is_superuser:
            return True
        
        # 检查学生状态
        try:
            from .models import Student
            student = Student.objects.get(student_id=request.user.user_id)
            if student.status in ['frozen', 'banned']:
                return False
        except Student.DoesNotExist:
            pass
        
        # 检查教师状态
        try:
            from .models import Teacher
            teacher = Teacher.objects.get(teacher_id=request.user.user_id)
            if teacher.status in ['frozen', 'banned']:
                return False
        except Teacher.DoesNotExist:
            pass
        
        return True


class IsNotBanned(permissions.BasePermission):
    """检查用户是否未被禁止登录"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 超级用户不受状态限制
        if request.user.is_superuser:
            return True

        # 业务管理员（UserRole：管理员/超级管理员/admin）：按管理员身份放行，
        # 避免因同 user_id 下存在已 banned 的 Student/Teacher 脏数据导致无法访问站内信等接口。
        from .agent_access import is_admin

        if is_admin(request.user):
            return True
        
        # 检查学生状态
        try:
            from .models import Student
            student = Student.objects.get(student_id=request.user.user_id)
            if student.status == 'banned':
                return False
        except Student.DoesNotExist:
            pass
        
        # 检查教师状态
        try:
            from .models import Teacher
            teacher = Teacher.objects.get(teacher_id=request.user.user_id)
            if teacher.status == 'banned':
                return False
        except Teacher.DoesNotExist:
            pass
        
        return True


class IsActiveAndNormal(permissions.BasePermission):
    """检查用户是否激活且状态正常（可以正常操作）"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 检查用户是否激活
        if not request.user.is_active:
            return False
        
        # 超级用户不受状态限制
        if request.user.is_superuser:
            return True
        
        # 检查学生状态
        try:
            from .models import Student
            student = Student.objects.get(student_id=request.user.user_id)
            if student.status != 'normal':
                return False
        except Student.DoesNotExist:
            pass
        
        # 检查教师状态
        try:
            from .models import Teacher
            teacher = Teacher.objects.get(teacher_id=request.user.user_id)
            if teacher.status != 'normal':
                return False
        except Teacher.DoesNotExist:
            pass
        
        return True


class CanLogin(permissions.BasePermission):
    """检查用户是否可以登录（激活且未被禁止）"""
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 检查用户是否激活
        if not request.user.is_active:
            return False
        
        # 超级用户不受状态限制
        if request.user.is_superuser:
            return True
        
        # 检查学生状态
        try:
            from .models import Student
            student = Student.objects.get(student_id=request.user.user_id)
            if student.status == 'banned':
                return False
        except Student.DoesNotExist:
            pass
        
        # 检查教师状态
        try:
            from .models import Teacher
            teacher = Teacher.objects.get(teacher_id=request.user.user_id)
            if teacher.status == 'banned':
                return False
        except Teacher.DoesNotExist:
            pass
        
        return True

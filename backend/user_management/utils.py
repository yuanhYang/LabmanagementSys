"""
权限管理工具类
"""
from .models import User, UserRole, RolePermission, Role, Permission


class PermissionManager:
    """权限管理器"""
    
    @staticmethod
    def assign_role_to_user(user, role_name):
        """为用户分配角色"""
        try:
            role = Role.objects.get(name=role_name)
            UserRole.objects.get_or_create(user=user, role=role)
            return True
        except Role.DoesNotExist:
            return False
    
    @staticmethod
    def assign_permission_to_role(role_name, resource, action):
        """为角色分配权限"""
        try:
            role = Role.objects.get(name=role_name)
            permission, created = Permission.objects.get_or_create(
                resource=resource,
                action=action,
                defaults={'description': f'{resource}的{action}权限'}
            )
            RolePermission.objects.get_or_create(role=role, permission=permission)
            return True
        except Role.DoesNotExist:
            return False
    
    @staticmethod
    def user_has_permission(user, resource, action):
        """检查用户是否有特定权限"""
        if user.is_superuser:
            return True
        
        user_roles = UserRole.objects.filter(user=user)
        role_ids = [ur.role.role_id for ur in user_roles]
        return RolePermission.objects.filter(
            role_id__in=role_ids,
            permission__resource=resource,
            permission__action=action
        ).exists()
    
    @staticmethod
    def user_has_role(user, role_name):
        """检查用户是否有特定角色"""
        if user.is_superuser:
            return True
        
        return UserRole.objects.filter(
            user=user,
            role__name=role_name
        ).exists()
    
    @staticmethod
    def get_user_permissions(user):
        """获取用户的所有权限"""
        if user.is_superuser:
            return Permission.objects.all()
        
        user_roles = UserRole.objects.filter(user=user)
        role_ids = [ur.role.role_id for ur in user_roles]
        return Permission.objects.filter(
            rolepermission__role_id__in=role_ids
        ).distinct()
    
    @staticmethod
    def get_user_roles(user):
        """获取用户的所有角色"""
        if user.is_superuser:
            return Role.objects.all()
        
        return Role.objects.filter(userrole__user=user)
    
    @staticmethod
    def create_default_roles_and_permissions():
        """创建默认的角色和权限"""
        
        # 创建角色
        roles_data = [
            ('超级管理员', '拥有所有权限'),
            ('管理员', '系统管理权限'),
            ('教师', '教学管理权限'),
            ('学生', '基础权限'),
        ]
        
        for name, description in roles_data:
            Role.objects.get_or_create(
                name=name,
                defaults={'description': description}
            )
        
        # 创建权限
        permissions_data = [
            # 用户管理权限
            ('user', 'create', '创建用户'),
            ('user', 'read', '查看用户'),
            ('user', 'update', '更新用户'),
            ('user', 'delete', '删除用户'),
            
            # 学生管理权限
            ('student', 'create', '创建学生'),
            ('student', 'read', '查看学生'),
            ('student', 'update', '更新学生'),
            ('student', 'delete', '删除学生'),
            
            # 设备管理权限
            ('device', 'create', '创建设备'),
            ('device', 'read', '查看设备'),
            ('device', 'update', '更新设备'),
            ('device', 'delete', '删除设备'),
            
            # 借用管理权限
            ('borrow', 'create', '创建借用记录'),
            ('borrow', 'read', '查看借用记录'),
            ('borrow', 'update', '更新借用记录'),
            ('borrow', 'return', '归还设备'),
            
            # 实验室管理权限
            ('lab', 'create', '创建实验室'),
            ('lab', 'read', '查看实验室'),
            ('lab', 'update', '更新实验室'),
            ('lab', 'delete', '删除实验室'),
            
            # 统计权限
            ('statistics', 'read', '查看统计信息'),
        ]
        
        for resource, action, description in permissions_data:
            Permission.objects.get_or_create(
                resource=resource,
                action=action,
                defaults={'description': description}
            )
        
        # 为超级管理员分配所有权限
        super_admin_role = Role.objects.get(name='超级管理员')
        all_permissions = Permission.objects.all()
        for permission in all_permissions:
            RolePermission.objects.get_or_create(
                role=super_admin_role,
                permission=permission
            )
        
        # 为管理员分配管理权限
        admin_role = Role.objects.get(name='管理员')
        admin_permissions = [
            ('user', 'read'), ('user', 'update'),
            ('student', 'create'), ('student', 'read'), ('student', 'update'),
            ('device', 'create'), ('device', 'read'), ('device', 'update'),
            ('borrow', 'create'), ('borrow', 'read'), ('borrow', 'update'), ('borrow', 'return'),
            ('lab', 'create'), ('lab', 'read'), ('lab', 'update'),
            ('statistics', 'read'),
        ]
        
        for resource, action in admin_permissions:
            try:
                permission = Permission.objects.get(resource=resource, action=action)
                RolePermission.objects.get_or_create(
                    role=admin_role,
                    permission=permission
                )
            except Permission.DoesNotExist:
                pass
        
        # 为教师分配教学权限
        teacher_role = Role.objects.get(name='教师')
        teacher_permissions = [
            ('student', 'read'),
            ('device', 'read'),
            ('borrow', 'create'), ('borrow', 'read'), ('borrow', 'update'),
            ('lab', 'read'),
        ]
        
        for resource, action in teacher_permissions:
            try:
                permission = Permission.objects.get(resource=resource, action=action)
                RolePermission.objects.get_or_create(
                    role=teacher_role,
                    permission=permission
                )
            except Permission.DoesNotExist:
                pass
        
        # 为学生分配基础权限
        student_role = Role.objects.get(name='学生')
        student_permissions = [
            ('student', 'read'),
            ('device', 'read'),
            ('borrow', 'read'),
            ('lab', 'read'),
        ]
        
        for resource, action in student_permissions:
            try:
                permission = Permission.objects.get(resource=resource, action=action)
                RolePermission.objects.get_or_create(
                    role=student_role,
                    permission=permission
                )
            except Permission.DoesNotExist:
                pass

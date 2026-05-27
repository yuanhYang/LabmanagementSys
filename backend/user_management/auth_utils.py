"""
认证工具类
"""
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from django.utils import timezone
from datetime import timedelta


def build_default_password(identifier: str, min_length: int = 6) -> str:
    identifier = (identifier or '').strip()
    if not identifier:
        return '000000'
    if len(identifier) >= min_length:
        return identifier
    return (identifier + ('0' * min_length))[:min_length]


class TokenManager:
    """Token管理器"""
    
    @staticmethod
    def create_or_refresh_token(user):
        """创建或刷新用户Token"""
        try:
            # 删除现有Token
            Token.objects.filter(user=user).delete()
        except:
            pass
        
        # 创建新Token
        token = Token.objects.create(user=user)
        return token
    
    @staticmethod
    def get_user_from_token(token_key):
        """从Token获取用户"""
        try:
            token = Token.objects.get(key=token_key)
            return token.user
        except Token.DoesNotExist:
            return None
    
    @staticmethod
    def delete_token(token_key):
        """删除Token"""
        try:
            Token.objects.get(key=token_key).delete()
            return True
        except Token.DoesNotExist:
            return False
    
    @staticmethod
    def delete_user_tokens(user):
        """删除用户的所有Token"""
        try:
            Token.objects.filter(user=user).delete()
            return True
        except:
            return False
    
    @staticmethod
    def is_token_valid(token_key):
        """检查Token是否有效"""
        try:
            token = Token.objects.get(key=token_key)
            return token.user.is_active
        except Token.DoesNotExist:
            return False
    
    @staticmethod
    def refresh_token_if_needed(token_key):
        """如果需要则刷新Token"""
        try:
            token = Token.objects.get(key=token_key)
            if not token.user.is_active:
                token.delete()
                return None
            return token
        except Token.DoesNotExist:
            return None


class AuthHelper:
    """认证助手"""
    
    @staticmethod
    def authenticate_user(username, password):
        """认证用户"""
        user = authenticate(username=username, password=password)
        if user and user.is_active:
            return user
        return None
    
    @staticmethod
    def login_user(user):
        """用户登录"""
        # 创建或刷新Token
        token = TokenManager.create_or_refresh_token(user)
        
        # 更新最后登录时间
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])
        
        return token
    
    @staticmethod
    def logout_user(user):
        """用户登出"""
        return TokenManager.delete_user_tokens(user)
    
    @staticmethod
    def get_user_info(user):
        """获取用户信息"""
        from .utils import PermissionManager
        from .models import Student, Teacher, Role, UserRole
        
        # 获取用户状态
        user_status = 'normal'  # 默认状态
        user_type = 'admin'  # 默认类型
        
        # 检查是否为管理员
        if user.is_superuser:
            user_status = 'normal'
            user_type = 'admin'
        else:
            # 检查学生状态
            try:
                student = Student.objects.get(student_id=user.user_id)
                user_status = student.status
                user_type = 'student'

                try:
                    student_role, _ = Role.objects.get_or_create(
                        name='学生',
                        defaults={'description': '学生用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=student_role)
                except Exception:
                    pass
            except Student.DoesNotExist:
                pass
            
            # 检查教师状态
            try:
                teacher = Teacher.objects.get(teacher_id=user.user_id)
                user_status = teacher.status
                user_type = 'teacher'

                try:
                    teacher_role, _ = Role.objects.get_or_create(
                        name='教师',
                        defaults={'description': '教师用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=teacher_role)
                except Exception:
                    pass
            except Teacher.DoesNotExist:
                pass
        
        return {
            'id': user.id,
            'user_id': user.user_id,
            'username': user.username,
            'name': user.name,
            'email': user.email,
            'domain_id': user.domain_id,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
            'is_superuser': user.is_superuser,
            'last_login': user.last_login,
            'status': user_status,  # 用户状态：normal, frozen, banned
            'user_type': user_type,  # 用户类型：admin, student, teacher
            'roles': [
                {
                    'role_id': role.role_id,
                    'name': role.name,
                    'description': role.description
                } for role in PermissionManager.get_user_roles(user)
            ],
            'permissions': [
                {
                    'perm_id': perm.perm_id,
                    'resource': perm.resource,
                    'action': perm.action,
                    'description': perm.description
                } for perm in PermissionManager.get_user_permissions(user)
            ]
        }

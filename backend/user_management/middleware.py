"""
认证中间件
"""
from django.utils.deprecation import MiddlewareMixin
from rest_framework.authtoken.models import Token
from django.http import JsonResponse
from django.utils import timezone


class TokenValidationMiddleware(MiddlewareMixin):
    """Token验证中间件"""
    
    def process_request(self, request):
        """处理请求前的Token验证"""
        # 只对API请求进行Token验证
        if not request.path.startswith('/api/'):
            return None
        
        # 跳过登录端点和验证码相关端点
        skip_paths = [
            '/api/users/login/', 
            '/api/users/logout/',
            '/api/auth/send-verification-code/',
            '/api/auth/verify-code/',
            '/api/auth/register/',
            '/api/auth/check-email/',
            '/api/auth/check-student-id/',
            '/api/auth/colleges/'
        ]
        if request.path in skip_paths:
            return None
        
        # 获取Token
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header.startswith('Token '):
            return None
        
        token_key = auth_header.split(' ')[1]
        
        try:
            token = Token.objects.get(key=token_key)
            # 检查用户是否激活
            if not token.user.is_active:
                token.delete()
                return JsonResponse({
                    'error': '用户账户已被禁用',
                    'code': 'USER_INACTIVE'
                }, status=401)
            
            # 更新最后活动时间
            token.user.last_login = timezone.now()
            token.user.save(update_fields=['last_login'])
            
        except Token.DoesNotExist:
            return JsonResponse({
                'error': 'Token无效或已过期',
                'code': 'TOKEN_INVALID'
            }, status=401)
        
        return None

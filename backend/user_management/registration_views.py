from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
import logging
from datetime import timedelta

from .models import Student, College, User, UserRole, Role
from .serializers import (
    StudentRegistrationSerializer, 
    VerificationCodeSerializer, 
    VerificationCodeVerifySerializer,
    CollegeSerializer
)
from .verification_service import get_verification_service

logger = logging.getLogger(__name__)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def send_verification_code(request):
    """发送验证码"""
    
    serializer = VerificationCodeSerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        purpose = serializer.validated_data.get('purpose', '注册验证')
        
        # 使用新的验证码服务
        verification_service = get_verification_service()
        
        try:
            success, message = verification_service.send_verification_email(email, purpose)
            
            if success:
                logger.info(f"验证码发送成功: {email}")
                return Response({
                    'message': message,
                    'email': email
                }, status=status.HTTP_200_OK)
            else:
                logger.warning(f"验证码发送失败: {email} - {message}")
                # 根据不同的错误类型返回不同的状态码
                if "频繁" in message or "过多" in message:
                    return Response({
                        'error': message
                    }, status=status.HTTP_429_TOO_MANY_REQUESTS)
                else:
                    return Response({
                        'error': message
                    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                    
        except Exception as e:
            logger.error(f"发送验证码异常: {email} - {e}")
            return Response({
                'error': f'系统错误: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def verify_code(request):
    """验证验证码"""
    serializer = VerificationCodeVerifySerializer(data=request.data)
    if serializer.is_valid():
        email = serializer.validated_data['email']
        code = serializer.validated_data['code']
        
        # 使用新的验证码服务
        verification_service = get_verification_service()
        
        try:
            success, message = verification_service.verify_code(email, code)
            
            if success:
                logger.info(f"验证码验证成功: {email}")
                return Response({
                    'message': message,
                    'verified': True
                }, status=status.HTTP_200_OK)
            else:
                logger.warning(f"验证码验证失败: {email} - {message}")
                return Response({
                    'error': message
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except Exception as e:
            logger.error(f"验证验证码异常: {email} - {e}")
            return Response({
                'error': f'系统错误: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def student_register(request):
    """学生注册"""
    serializer = StudentRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        try:
            # 创建学生和用户
            student = serializer.save()
            
            # 自动分配学生角色
            try:
                # 获取或创建学生角色
                student_role, created = Role.objects.get_or_create(
                    name='学生',
                    defaults={'description': '学生用户角色'}
                )
                
                # 获取对应的用户
                user = User.objects.get(user_id=student.student_id)
                
                # 分配角色
                UserRole.objects.get_or_create(
                    user=user,
                    role=student_role
                )
            except Exception as role_error:
                # 角色分配失败不影响注册成功
                logger.warning(f"角色分配失败: {role_error}")
            
            return Response({
                'message': '注册成功',
                'student_id': student.student_id,
                'name': student.name
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            logger.error(f"学生注册失败: {e}")
            return Response({
                'error': f'注册失败：{str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    else:
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@csrf_exempt
@api_view(['GET'])
@permission_classes([AllowAny])
def get_colleges(request):
    """获取学院列表"""
    colleges = College.objects.all()
    serializer = CollegeSerializer(colleges, many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def check_email_availability(request):
    """检查邮箱是否可用"""
    email = request.data.get('email')
    if not email:
        return Response({
            'error': '邮箱地址不能为空'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 检查邮箱是否已被使用
    from .models import Teacher
    user_exists = User.objects.filter(email=email).exists()
    teacher_exists = Teacher.objects.filter(email=email).exists()
    
    is_available = not (user_exists or teacher_exists)
    
    return Response({
        'email': email,
        'available': is_available,
        'message': '邮箱可用' if is_available else '邮箱已被使用'
    }, status=status.HTTP_200_OK)


@csrf_exempt
@api_view(['POST'])
@permission_classes([AllowAny])
def check_student_id_availability(request):
    """检查学号是否可用"""
    student_id = request.data.get('student_id')
    if not student_id:
        return Response({
            'error': '学号不能为空'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # 检查学号是否已存在
    exists = Student.objects.filter(student_id=student_id).exists()
    
    return Response({
        'student_id': student_id,
        'available': not exists,
        'message': '学号可用' if not exists else '学号已存在'
    }, status=status.HTTP_200_OK)

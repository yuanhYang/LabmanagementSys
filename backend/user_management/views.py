from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import authenticate, login, logout
from django.db.models import Q, Count, Exists, OuterRef, Case, When, Value, BooleanField
from django.db import models
from django.utils import timezone
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import logging
import os
from .permissions import IsAdminUser, IsSuperUser, HasResourcePermission, HasAnyPermission, IsOwnerOrAdmin, StudentPermission, DevicePermission, BorrowPermission, IsNotFrozenOrBanned, IsNotBanned, IsActiveAndNormal, CanLogin
from .auth_utils import AuthHelper, TokenManager, build_default_password
from .redis_client import get_redis_client
from .models import (
    User, Role, Permission, UserRole, RolePermission,
    Student, Teacher, Device, Lab, BorrowRecord, MaintenanceRecord, LoginRecord,
    College, TeacherLabAssociation, BorrowRequest, BorrowExtensionRequest, Message, MessageRead
)
from .serializers import (
    UserSerializer, UserLoginSerializer, RoleSerializer, PermissionSerializer,
    UserRoleSerializer, RolePermissionSerializer, StudentSerializer, TeacherSerializer,
    DeviceSerializer, LabSerializer, BorrowRecordSerializer,
    MaintenanceRecordSerializer, StatisticsSerializer, LoginRecordSerializer, LoginStatsSerializer,
    CollegeSerializer, TeacherLabAssociationSerializer, BorrowRequestSerializer,
    BorrowExtensionRequestSerializer, MessageSerializer, MessageReadSerializer, NotificationSerializer
)

# 设置日志记录器
logger = logging.getLogger(__name__)


class QueryPageSizePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 200


class SimpleUpdateResponseMixin:
    def _simple_update(self, request, success_message: str, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response({'success': True, 'message': success_message}, status=status.HTTP_200_OK)


def _device_capacity(device):
    if getattr(device, 'allow_concurrent_borrow', False):
        return max(int(getattr(device, 'max_concurrent_borrows', None) or 1), 1)
    return 1


def _count_active_borrows_for_update(device):
    return BorrowRecord.objects.select_for_update().filter(device=device, status='borrowed').count()


def _apply_device_borrow_state(device, borrowed_count: int, capacity: int, borrower=None, borrow_date=None, expected_return_date=None):
    device.status = 'borrowed' if borrowed_count >= capacity else 'available'
    if capacity == 1 and borrower is not None:
        device.current_borrower = borrower
        device.current_borrow_date = borrow_date
        device.current_expected_return_date = expected_return_date
    else:
        device.current_borrower = None
        device.current_borrow_date = None
        device.current_expected_return_date = None
    device.save()


@method_decorator(csrf_exempt, name='dispatch')
class UserViewSet(viewsets.ModelViewSet):
    """用户管理视图集"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]  # 默认允许匿名访问，具体权限在get_permissions中设置
    
    def get_queryset(self):
        queryset = User.objects.all()
        domain_id = self.request.query_params.get('domain_id')
        search = self.request.query_params.get('search')
        
        if domain_id:
            queryset = queryset.filter(domain_id=domain_id)
        
        if search:
            # 构建搜索条件
            search_conditions = Q()
            
            # 1. 搜索User表中的基本信息
            search_conditions |= Q(user_id__icontains=search)
            search_conditions |= Q(name__icontains=search)
            search_conditions |= Q(username__icontains=search)
            
            # 2. 搜索Student表中的学号
            student_ids = Student.objects.filter(
                student_id__icontains=search,
                status='normal'  # 只搜索状态正常的学生
            ).values_list('student_id', flat=True)
            
            if student_ids:
                search_conditions |= Q(user_id__in=student_ids)
            
            # 3. 搜索Teacher表中的工号
            teacher_ids = Teacher.objects.filter(
                teacher_id__icontains=search,
                status='normal'  # 只搜索状态正常的教师
            ).values_list('teacher_id', flat=True)
            
            if teacher_ids:
                search_conditions |= Q(user_id__in=teacher_ids)
            
            # 4. 通过姓名搜索Student表
            student_names = Student.objects.filter(
                name__icontains=search,
                status='normal'
            ).values_list('name', flat=True)
            
            if student_names:
                search_conditions |= Q(name__in=student_names)
            
            # 5. 通过姓名搜索Teacher表
            teacher_names = Teacher.objects.filter(
                name__icontains=search,
                status='normal'
            ).values_list('name', flat=True)
            
            if teacher_names:
                search_conditions |= Q(name__in=teacher_names)
            
            queryset = queryset.filter(search_conditions)
        
        # 过滤掉状态不正常的用户
        queryset = queryset.filter(is_active=True)
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        """重写list方法，为搜索提供更多结果"""
        queryset = self.get_queryset()
        
        # 如果是搜索请求，限制结果数量但提供更多选项
        search = request.query_params.get('search')
        if search:
            # 先获取总数
            total_count = queryset.count()
            # 搜索时最多返回20个结果
            queryset = queryset[:20]
            # 获取实际返回的结果数量
            actual_count = len(queryset)
        else:
            total_count = queryset.count()
            actual_count = total_count
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'results': serializer.data,
            'count': actual_count,
            'total_count': total_count if search else actual_count
        })
    
    def get_permissions(self):
        """根据操作类型设置不同的权限"""
        if self.action == 'login':
            # 登录端点：允许匿名访问
            permission_classes = [permissions.AllowAny]
        elif self.action in ['me', 'logout', 'refresh_token']:
            # 用户信息相关端点：允许可以登录的用户访问
            permission_classes = [CanLogin]
        elif self.action in ['list', 'retrieve']:
            # 搜索和查看用户信息：所有认证用户都可以
            permission_classes = [permissions.IsAuthenticated]
        else:
            # 创建、更新、删除：只有管理员可以
            permission_classes = [IsAdminUser]
        
        return [permission() for permission in permission_classes]
    
    @swagger_auto_schema(
        operation_summary="用户登录",
        operation_description="管理员用户登录，返回Token用于后续API认证",
        request_body=UserLoginSerializer,
        responses={
            200: openapi.Response(
                description="登录成功",
                examples={
                    "application/json": {
                        "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
                        "user": {
                            "id": 1,
                            "user_id": "admin001",
                            "username": "admin",
                            "name": "管理员",
                            "email": "admin@example.com",
                            "domain_id": 1,
                            "is_active": True
                        }
                    }
                }
            ),
            400: openapi.Response(description="用户名或密码错误")
        },
        tags=['认证']
    )
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def login(self, request):
        """用户登录"""
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            
            # 记录登录信息
            LoginRecord.objects.create(
                user=user,
                login_time=timezone.now(),
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                login_type='web'
            )
            
            # 使用新的认证系统
            token = AuthHelper.login_user(user)
            user_info = AuthHelper.get_user_info(user)
            
            return Response({
                'token': token.key,
                'user': user_info,
                'message': '登录成功'
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        """用户登出"""
        # 使用新的认证系统
        success = AuthHelper.logout_user(request.user)
        if success:
            return Response({'message': '登出成功'})
        else:
            return Response({'message': '登出成功'}, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get', 'put'])
    def me(self, request):
        """获取或更新当前用户信息"""
        if request.method == 'GET':
            user_info = AuthHelper.get_user_info(request.user)
            return Response(user_info)
        elif request.method == 'PUT':
            user = request.user
            serializer = UserSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                # 保存用户信息
                serializer.save()
                
                # 同步更新Student表中的name字段
                try:
                    student = Student.objects.get(student_id=user.user_id)
                    if 'name' in serializer.validated_data:
                        student.name = serializer.validated_data['name']
                        student.save()
                except Student.DoesNotExist:
                    # 如果不是学生，忽略
                    pass
                
                # 同步更新Teacher表中的name字段
                try:
                    teacher = Teacher.objects.get(teacher_id=user.user_id)
                    if 'name' in serializer.validated_data:
                        teacher.name = serializer.validated_data['name']
                        teacher.save()
                except Teacher.DoesNotExist:
                    # 如果不是教师，忽略
                    pass
                
                user_info = AuthHelper.get_user_info(user)
                return Response(user_info)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def refresh_token(self, request):
        """刷新Token"""
        token = AuthHelper.login_user(request.user)
        user_info = AuthHelper.get_user_info(request.user)
        return Response({
            'token': token.key,
            'user': user_info,
            'message': 'Token刷新成功'
        })

    @action(detail=False, methods=['post'])
    def impersonate(self, request):
        """管理员调试：切换为指定用户（模拟登录）"""
        enabled = str(os.environ.get('ENABLE_DEBUG_IMPERSONATE', '')).strip().lower() in {
            '1',
            'true',
            'yes',
            'on',
        }
        if not enabled:
            return Response({'error': '该功能未启用'}, status=status.HTTP_403_FORBIDDEN)

        # 必须是管理员
        user = request.user
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        if not (user.is_superuser or '管理员' in role_names or 'admin' in role_names):
            return Response({'error': '没有权限执行该操作'}, status=status.HTTP_403_FORBIDDEN)

        target_user_id = (request.data.get('user_id') or '').strip()
        target_username = (request.data.get('username') or '').strip()
        if not target_user_id and not target_username:
            return Response({'error': '请提供 user_id 或 username'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            if target_user_id:
                target_user = User.objects.get(user_id=target_user_id)
            else:
                target_user = User.objects.get(username=target_username)
        except User.DoesNotExist:
            return Response({'error': '目标用户不存在'}, status=status.HTTP_404_NOT_FOUND)

        token = AuthHelper.login_user(target_user)
        user_info = AuthHelper.get_user_info(target_user)
        return Response({'token': token.key, 'user': user_info, 'message': '切换用户成功'})
    
    @action(detail=True, methods=['post'])
    def assign_role(self, request, pk=None):
        """为用户分配角色"""
        user = self.get_object()
        role_id = request.data.get('role_id')
        if not role_id:
            return Response({'error': '角色ID不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            role = Role.objects.get(role_id=role_id)
            UserRole.objects.get_or_create(user=user, role=role)
            return Response({'message': '角色分配成功'})
        except Role.DoesNotExist:
            return Response({'error': '角色不存在'}, status=status.HTTP_400_BAD_REQUEST)
    
    
    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def change_password(self, request):
        """修改密码"""
        user = request.user
        current_password = request.data.get('current_password')
        new_password = request.data.get('new_password')
        
        if not current_password or not new_password:
            return Response({'error': '请提供当前密码和新密码'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 验证当前密码
        if not user.check_password(current_password):
            return Response({'error': '当前密码错误'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 设置新密码
        user.set_password(new_password)
        user.save()
        
        return Response({'message': '密码修改成功'})


class RoleViewSet(viewsets.ModelViewSet):
    """角色管理视图集"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAdminUser]  # 只有管理员可以管理角色
    
    @action(detail=True, methods=['post'])
    def assign_permission(self, request, pk=None):
        """为角色分配权限"""
        role = self.get_object()
        perm_id = request.data.get('perm_id')
        if not perm_id:
            return Response({'error': '权限ID不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            permission = Permission.objects.get(perm_id=perm_id)
            RolePermission.objects.get_or_create(role=role, permission=permission)
            return Response({'message': '权限分配成功'})
        except Permission.DoesNotExist:
            return Response({'error': '权限不存在'}, status=status.HTTP_400_BAD_REQUEST)


class PermissionViewSet(viewsets.ModelViewSet):
    """权限管理视图集"""
    queryset = Permission.objects.all()
    serializer_class = PermissionSerializer
    permission_classes = [IsAdminUser]  # 只有管理员可以管理权限


class StudentViewSet(SimpleUpdateResponseMixin, viewsets.ModelViewSet):
    """学生管理视图集"""
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated]  # 改为只需要登录即可访问
    
    def get_queryset(self):
        queryset = Student.objects.all()
        
        # 如果不是管理员或教师，只能看到自己的信息
        if not self.request.user.is_superuser and not self.request.user.is_anonymous:
            # 检查是否有管理员或教师角色
            from .models import UserRole
            admin_roles = UserRole.objects.filter(
                user=self.request.user,
                role__name__in=['管理员', '超级管理员', 'admin', '教师', 'teacher']
            ).exists()
            
            if not admin_roles:
                # 普通学生用户只能看到自己的信息
                # 这里需要根据实际业务逻辑来匹配学生记录
                # 假设用户表中的user_id对应学生表中的student_id
                queryset = queryset.filter(student_id=self.request.user.user_id)
        
        # 管理员和教师可以按条件筛选
        if self.request.user.is_superuser or self._is_admin_or_teacher():
            student_id = self.request.query_params.get('student_id')
            name = self.request.query_params.get('name')
            class_no = self.request.query_params.get('class_no')
            
            if student_id:
                queryset = queryset.filter(student_id__icontains=student_id)
            if name:
                queryset = queryset.filter(name__icontains=name)
            if class_no:
                queryset = queryset.filter(class_no__icontains=class_no)
        
        return queryset
    
    def _is_admin(self):
        """检查当前用户是否为管理员"""
        from .models import UserRole
        return UserRole.objects.filter(
            user=self.request.user,
            role__name__in=['管理员', '超级管理员', 'admin']
        ).exists()
    
    def _is_admin_or_teacher(self):
        """检查当前用户是否为管理员或教师"""
        from .models import UserRole
        return UserRole.objects.filter(
            user=self.request.user,
            role__name__in=['管理员', '超级管理员', 'admin', '教师', 'teacher']
        ).exists()
    
    def perform_create(self, serializer):
        """创建学生时自动关联User"""
        # 只有管理员和教师可以创建学生
        if not self._is_admin_or_teacher() and not self.request.user.is_superuser:
            raise serializers.ValidationError('只有管理员和教师可以创建学生')
        
        # 获取学生数据
        student_data = serializer.validated_data
        student_id = student_data.get('student_id')
        email = student_data.get('email')
        
        # 检查是否已存在对应的User
        try:
            user = User.objects.get(user_id=student_id)
            # 如果User存在，更新邮箱等信息
            if email:
                user.email = email
            if not user.has_usable_password():
                user.set_password(build_default_password(student_id))
            user.save()
        except User.DoesNotExist:
            # 如果User不存在，创建新的User
            user = User.objects.create(
                user_id=student_id,
                username=student_id,
                name=student_data.get('name', ''),
                email=email or '',
                is_active=True,
                status='normal'
            )
            user.set_password(build_default_password(student_id))
            user.save()

        # 确保学生角色存在并分配（避免权限缺失导致无法借用/看不到权限卡片）
        try:
            student_role, _ = Role.objects.get_or_create(
                name='学生',
                defaults={'description': '学生用户角色'}
            )
            UserRole.objects.get_or_create(user=user, role=student_role)
        except Exception:
            pass
        
        # 保存学生信息
        serializer.save()
    
    def perform_update(self, serializer):
        """更新学生信息时同步更新User信息"""
        student = serializer.instance
        student_data = serializer.validated_data
        
        # 检查权限：管理员和教师可以更新任何学生信息，普通学生只能更新自己的信息
        is_admin_or_teacher = self._is_admin_or_teacher() or self.request.user.is_superuser
        is_own_record = student.student_id == self.request.user.user_id
        
        if not is_admin_or_teacher and not is_own_record:
            raise serializers.ValidationError('只能更新自己的信息')
        
        # 普通学生用户只能更新特定字段（注意：email字段由serializer处理，不在这里检查）
        if is_own_record and not is_admin_or_teacher:
            allowed_fields = ['name', 'telephone', 'address']  # 移除email，因为它在serializer中处理
            restricted_fields = [field for field in student_data.keys() if field not in allowed_fields]
            if restricted_fields:
                raise serializers.ValidationError(f'普通学生用户只能更新以下字段: {", ".join(allowed_fields + ["email"])}')
        
        # 更新对应的User信息（注意：email字段由serializer处理，不在这里处理）
        try:
            user = User.objects.get(user_id=student.student_id)
            if 'name' in student_data:
                user.name = student_data['name']
            if 'status' in student_data and is_admin_or_teacher:
                user.status = student_data['status']
            user.save()
        except User.DoesNotExist:
            # 如果User不存在，创建新的User（注意：email由serializer处理）
            User.objects.create(
                user_id=student.student_id,
                username=student.student_id,
                name=student_data.get('name', ''),
                email='',  # 邮箱由serializer处理
                is_active=True,
                status=student_data.get('status', 'normal')
            )
        
        # 保存学生信息
        serializer.save()

    @action(detail=True, methods=['post'])
    def set_login_password(self, request, pk=None):
        """管理员修改学生登录密码（或重置为默认密码）"""
        # 仅管理员允许（教师不允许，避免越权改密）
        user = request.user
        role_names = list(
            UserRole.objects.filter(user=user).values_list('role__name', flat=True)
        )
        is_admin = user.is_superuser or any(r in ['管理员', '超级管理员', 'admin'] for r in role_names)
        if not is_admin:
            return Response({'error': '没有权限修改学生密码'}, status=status.HTTP_403_FORBIDDEN)

        student = self.get_object()
        new_password = (request.data.get('new_password') or '').strip()
        reset_default = str(request.data.get('reset_default', '')).lower() in ['1', 'true', 'yes', 'on']

        if not new_password and not reset_default:
            return Response({'error': '请提供 new_password 或 reset_default=true'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_user = User.objects.get(user_id=student.student_id)
        except User.DoesNotExist:
            return Response({'error': '未找到该学生对应的登录账号'}, status=status.HTTP_404_NOT_FOUND)

        if reset_default:
            new_password = build_default_password(student.student_id)
        elif len(new_password) < 6:
            return Response({'error': '新密码长度至少 6 位'}, status=status.HTTP_400_BAD_REQUEST)

        target_user.set_password(new_password)
        target_user.save(update_fields=['password'])
        return Response({'message': '学生登录密码已更新'})
    
    def update(self, request, *args, **kwargs):
        """重写update方法，返回简单的成功响应"""
        return self._simple_update(request, '学生信息更新成功', *args, **kwargs)
    
    def perform_destroy(self, instance):
        """删除学生时同时删除对应的User"""
        # 只有管理员可以删除学生
        if not self.request.user.is_superuser and not self._is_admin():
            raise serializers.ValidationError('只有管理员可以删除学生')
        
        # 删除对应的User
        try:
            user = User.objects.get(user_id=instance.student_id)
            user.delete()
        except User.DoesNotExist:
            pass
        
        # 删除学生
        instance.delete()
    
    @action(detail=True, methods=['get'])
    def borrow_history(self, request, pk=None):
        """获取学生借用历史"""
        student = self.get_object()
        borrow_records = student.borrowrecord_set.all().order_by('-borrow_date')
        serializer = BorrowRecordSerializer(borrow_records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        """获取当前学生信息"""
        # 直接使用用户的user_id作为student_id
        try:
            student = Student.objects.get(student_id=request.user.user_id)
            serializer = StudentSerializer(student)
            return Response(serializer.data)
        except Student.DoesNotExist:
            return Response({'error': '学生信息不存在'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def me_borrows(self, request):
        """获取当前学生的借用记录"""
        # 直接使用用户的user_id作为student_id
        try:
            student = Student.objects.get(student_id=request.user.user_id)
            borrow_records = student.borrowrecord_set.all().order_by('-borrow_date')
            serializer = BorrowRecordSerializer(borrow_records, many=True)
            return Response(serializer.data)
        except Student.DoesNotExist:
            return Response({'error': '学生信息不存在'}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['put'], permission_classes=[IsAdminUser])
    def status(self, request, pk=None):
        """更新学生状态"""
        student = self.get_object()
        
        is_active = request.data.get('is_active')
        new_status = request.data.get('status')
        reason = request.data.get('reason', '')
        
        # 记录旧状态
        old_status = student.status
        
        # 更新Student模型的状态
        if new_status and new_status in ['normal', 'frozen', 'banned']:
            student.status = new_status
            student.status_reason = reason
            student.status_changed_at = timezone.now()
            student.save()
            
            # 根据状态自动设置User的is_active
            # normal和frozen状态允许登录，banned状态禁止登录
            if new_status == 'banned':
                is_active = False
            else:
                is_active = True
        
        # 如果is_active没有被状态设置覆盖，使用请求中的值
        if is_active is None:
            is_active = request.data.get('is_active')
        
        # 更新对应的User模型的is_active状态
        if is_active is not None:
            # 尝试多种方式查找对应的User
            user = None
            try:
                # 方式1: 根据student_id查找
                user = User.objects.get(user_id=student.student_id)
            except User.DoesNotExist:
                try:
                    # 方式2: 根据姓名查找
                    user = User.objects.get(name=student.name)
                except User.DoesNotExist:
                    try:
                        # 方式3: 根据用户名查找
                        user = User.objects.get(username=student.student_id)
                    except User.DoesNotExist:
                        pass
            
            if user:
                user.is_active = is_active
                user.save()
                
                # 如果状态发生变化，发送站内信通知
                if old_status != new_status and user:
                    self._send_status_change_notification(request, user, old_status, new_status, reason)
        
        serializer = StudentSerializer(student)
        return Response(serializer.data)
    
    def _send_status_change_notification(self, request, user, old_status, new_status, reason):
        """发送状态变更通知"""
        from datetime import timedelta
        
        status_display = {
            'normal': '正常',
            'frozen': '冻结',
            'banned': '禁止登录'
        }
        
        old_display = status_display.get(old_status, old_status)
        new_display = status_display.get(new_status, new_status)
        
        subject = f"账户状态变更通知"
        content = f"您的账户状态已从【{old_display}】变更为【{new_display}】。"
        
        if reason:
            content += f"\n\n变更原因：{reason}"
        
        if new_status == 'frozen':
            content += "\n\n注意：您的账户已被冻结，可以登录查看信息但无法进行借用等操作。"
        elif new_status == 'banned':
            content += "\n\n注意：您的账户已被禁止登录，请联系管理员。"
        elif new_status == 'normal':
            content += "\n\n您的账户已恢复正常，可以正常使用所有功能。"
        
        # 创建站内信
        Message.objects.create(
            sender=request.user,  # 发送者为当前操作的管理员
            recipient=user,
            subject=subject,
            content=content,
            message_type='system',
            scope='individual',
            expires_at=timezone.now() + timedelta(days=30)  # 30天后过期
        )


class LabViewSet(SimpleUpdateResponseMixin, viewsets.ModelViewSet):
    """实验室管理视图集"""
    queryset = Lab.objects.all()
    serializer_class = LabSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=True, methods=['get'])
    def devices(self, request, pk=None):
        """获取实验室设备"""
        lab = self.get_object()
        devices = lab.device_set.all()
        serializer = DeviceSerializer(devices, many=True)
        return Response(serializer.data)
    
    def update(self, request, *args, **kwargs):
        """重写update方法，返回简单的成功响应"""
        return self._simple_update(request, '实验室信息更新成功', *args, **kwargs)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def set_principal_teacher(self, request, pk=None):
        lab = self.get_object()

        teacher_id = request.data.get('teacher_id', None)
        if not teacher_id:
            return Response({'error': '缺少参数 teacher_id'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            teacher = Teacher.objects.get(id=teacher_id)
        except Teacher.DoesNotExist:
            return Response({'error': '教师不存在'}, status=status.HTTP_404_NOT_FOUND)

        if teacher.status != 'normal':
            return Response({'error': '只能选择状态为正常的教师'}, status=status.HTTP_400_BAD_REQUEST)

        lab.principal = teacher.name
        lab.save()

        teacher.lab = lab
        if not teacher.college:
            teacher.college = lab.college
        teacher.save()

        TeacherLabAssociation.objects.get_or_create(
            teacher=teacher,
            lab=lab,
            defaults={'permission_level': 'admin'}
        )

        return Response(LabSerializer(lab).data, status=status.HTTP_200_OK)


class DeviceViewSet(SimpleUpdateResponseMixin, viewsets.ModelViewSet):
    """设备管理视图集"""
    queryset = Device.objects.all()
    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated, IsActiveAndNormal]  # 允许所有认证用户查看设备
    
    def get_permissions(self):
        """根据操作类型设置不同的权限"""
        if self.action in ['list', 'retrieve', 'detail_info', 'borrow_history', 'maintenance_history', 'teachers']:
            # 查看设备列表、详情、详细信息、借用历史、维护历史、教师列表只需要认证
            permission_classes = [permissions.IsAuthenticated, IsActiveAndNormal]
        else:
            # 创建、更新、删除需要设备管理权限
            permission_classes = [DevicePermission]
        
        return [permission() for permission in permission_classes]
    
    def get_queryset(self):
        queryset = Device.objects.all()
        status = self.request.query_params.get('status')
        lab = self.request.query_params.get('lab')
        search = self.request.query_params.get('search')
        
        if status:
            queryset = queryset.filter(status=status)
        if lab:
            queryset = queryset.filter(lab=lab)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(model__icontains=search) |
                Q(description__icontains=search)
            )
        
        return queryset.order_by('device_id')
    
    @action(detail=True, methods=['get'])
    def borrow_history(self, request, pk=None):
        """获取设备借用历史"""
        device = self.get_object()
        borrow_records = device.borrowrecord_set.all().order_by('-borrow_date')
        serializer = BorrowRecordSerializer(borrow_records, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def maintenance_history(self, request, pk=None):
        """获取设备维护历史"""
        device = self.get_object()
        maintenance_records = device.maintenancerecord_set.all().order_by('-maintenance_date')
        serializer = MaintenanceRecordSerializer(maintenance_records, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def teachers(self, request, pk=None):
        """获取设备所属实验室的教师列表"""
        device = self.get_object()
        
        # 获取设备所属实验室的教师，只返回状态为normal的教师
        teachers = Teacher.objects.filter(
            lab=device.lab,
            status='normal'  # 只返回状态为normal的教师
        )
        
        # 序列化教师信息
        teacher_data = []
        for teacher in teachers:
            teacher_data.append({
                'id': teacher.id,  # 使用Teacher模型的主键ID
                'teacher_id': teacher.teacher_id,
                'name': teacher.name,
                'email': teacher.email,
                'telephone': teacher.telephone,
                'position': teacher.position
            })
        
        # 如果没有找到教师，返回管理员信息
        if not teacher_data:
            # 获取所有管理员用户
            from .models import UserRole
            admin_users = UserRole.objects.filter(
                role__name__in=['管理员', '超级管理员', 'admin']
            ).select_related('user')
            
            for user_role in admin_users:
                teacher_data.append({
                    'id': user_role.user.id,
                    'teacher_id': user_role.user.user_id,
                    'name': user_role.user.name,
                    'email': user_role.user.email,
                    'telephone': user_role.user.telephone or '',
                    'position': '管理员'
                })
        
        return Response(teacher_data)
    
    @action(detail=True, methods=['get'])
    def available_time_slots(self, request, pk=None):
        """获取设备可用时间段"""
        device = self.get_object()
        
        # 获取查询参数
        start_date_str = request.query_params.get('start_date')
        end_date_str = request.query_params.get('end_date')
        duration_hours = int(request.query_params.get('duration_hours', 1))
        
        if not start_date_str or not end_date_str:
            return Response({'error': '请提供start_date和end_date参数'}, status=400)
        
        try:
            from datetime import datetime
            start_date = datetime.fromisoformat(start_date_str.replace('Z', '+00:00'))
            end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
            
            # 获取可用时间段
            available_slots = device.get_available_time_slots(start_date, end_date, duration_hours)
            
            return Response({
                'device_id': device.device_id,
                'device_name': device.name,
                'available_slots': available_slots,
                'total_slots': len(available_slots)
            })
            
        except ValueError as e:
            return Response({'error': f'日期格式错误: {str(e)}'}, status=400)
        except Exception as e:
            return Response({'error': f'获取可用时间段失败: {str(e)}'}, status=500)
    
    @action(detail=True, methods=['get'])
    def detail_info(self, request, pk=None):
        """获取设备详细信息"""
        device = self.get_object()
        
        # 获取当前借用信息
        current_borrow = device.borrowrecord_set.filter(status='borrowed').first()
        
        # 获取借用历史（最近10条）
        borrow_history = device.borrowrecord_set.all().order_by('-borrow_date')[:10]
        
        # 获取维护历史（最近5条）
        maintenance_history = device.maintenancerecord_set.all().order_by('-maintenance_date')[:5]
        
        # 构建详细信息
        detail_data = {
            'device': DeviceSerializer(device).data,
            'current_borrow': BorrowRecordSerializer(current_borrow).data if current_borrow else None,
            'borrow_history': BorrowRecordSerializer(borrow_history, many=True).data,
            'maintenance_history': MaintenanceRecordSerializer(maintenance_history, many=True).data,
            'statistics': {
                'total_borrows': device.borrowrecord_set.count(),
                'current_borrows': device.borrowrecord_set.filter(status='borrowed').count(),
                'returned_borrows': device.borrowrecord_set.filter(status='returned').count(),
                'overdue_borrows': device.borrowrecord_set.filter(status='overdue').count(),
                'maintenance_count': device.maintenancerecord_set.count()
            }
        }
        
        return Response(detail_data)
    
    def update(self, request, *args, **kwargs):
        """重写update方法，返回简单的成功响应"""
        return self._simple_update(request, '设备信息更新成功', *args, **kwargs)


class BorrowRecordViewSet(viewsets.ModelViewSet):
    """借用记录管理视图集"""
    queryset = BorrowRecord.objects.all()
    serializer_class = BorrowRecordSerializer
    permission_classes = [BorrowPermission, IsActiveAndNormal]  # 使用借用管理权限和状态检查
    
    def get_queryset(self):
        queryset = BorrowRecord.objects.all()
        status = self.request.query_params.get('status')
        student = self.request.query_params.get('student')
        device = self.request.query_params.get('device')
        search = self.request.query_params.get('search')
        
        # 如果不是管理员或教师，只能查看自己的借用记录
        if not self.request.user.is_superuser and not self.request.user.is_anonymous:
            # 检查是否有管理员或教师角色
            from .models import UserRole
            admin_roles = UserRole.objects.filter(
                user=self.request.user,
                role__name__in=['管理员', '超级管理员', 'admin', '教师', 'teacher']
            ).exists()
            
            if not admin_roles:
                # 普通学生用户只能看到自己的借用记录
                # 通过学生表关联查找对应的学生记录
                try:
                    student_obj = Student.objects.get(student_id=self.request.user.user_id)
                    queryset = queryset.filter(student=student_obj)
                except Student.DoesNotExist:
                    # 如果找不到对应的学生记录，返回空查询集
                    queryset = queryset.none()
        
        if status:
            queryset = queryset.filter(status=status)
        if student:
            queryset = queryset.filter(student=student)
        if device:
            queryset = queryset.filter(device=device)
        if search:
            queryset = queryset.filter(
                Q(student__name__icontains=search) |
                Q(student__student_id__icontains=search) |
                Q(device__name__icontains=search) |
                Q(device__model__icontains=search)
            )
        
        return queryset.order_by('-borrow_date')
    
    def perform_create(self, serializer):
        """创建借用记录时自动设置登记教师"""
        # 检查用户是否有教师权限
        from .utils import PermissionManager
        if not PermissionManager.user_has_role(self.request.user, '教师') and not self.request.user.is_superuser:
            raise serializers.ValidationError('只有教师可以登记设备借用')
        
        redis = get_redis_client()
        device_id = serializer.validated_data.get('device').device_id if serializer.validated_data.get('device') else None
        lock_key = f"lock:device:borrow:{device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            raise serializers.ValidationError('系统繁忙，请稍后重试')

        try:
            from django.db import transaction
            with transaction.atomic():
                device = Device.objects.select_for_update().get(device_id=device_id)

                capacity = _device_capacity(device)
                active_borrows = _count_active_borrows_for_update(device)
                if active_borrows >= capacity:
                    raise serializers.ValidationError('设备数量不足，无法登记借用')

                # 自动设置登记教师为当前用户
                borrow_record = serializer.save(registered_by=self.request.user)

                _apply_device_borrow_state(
                    device,
                    borrowed_count=active_borrows + 1,
                    capacity=capacity,
                    borrower=borrow_record.student,
                    borrow_date=borrow_record.borrow_date,
                    expected_return_date=borrow_record.expected_return_date,
                )
        finally:
            redis.release_lock(lock_key, lock_token)
        
        # 发送借用成功消息
        self._send_borrow_success_notification(serializer.instance)
    
    def perform_update(self, serializer):
        """更新借用记录"""
        # 检查用户是否有教师权限
        from .utils import PermissionManager
        if not PermissionManager.user_has_role(self.request.user, '教师') and not self.request.user.is_superuser:
            raise serializers.ValidationError('只有教师可以修改设备借用记录')
        
        # 获取原始状态
        original_status = serializer.instance.status
        borrow_record = serializer.save()
        
        # 如果状态发生变化，发送邮件通知
        if original_status != borrow_record.status:
            self._send_borrow_status_email(borrow_record, original_status, borrow_record.status)
    
    def _send_borrow_status_email(self, borrow_record, old_status, new_status):
        """发送借用状态变更邮件通知"""
        try:
            from .notification_utils import send_borrow_record_status_notification
            send_borrow_record_status_notification(borrow_record, old_status, new_status)
        except Exception as e:
            logger.error(f"发送借用状态变更邮件失败: {e}")
    
    def _send_return_notification(self, borrow_request, borrow_record):
        """发送设备归还消息通知（包含站内信和邮件）"""
        try:
            from .models import Message, User
            
            # 获取学生对应的用户
            student_user = User.objects.get(user_id=borrow_request.student.student_id)
            
            # 创建归还通知消息
            message = Message.objects.create(
                sender=self.request.user,
                recipient=student_user,
                subject=f"设备已归还 - {borrow_request.device.name}",
                content=f"您借用的设备 {borrow_request.device.name} 已成功归还。归还时间：{borrow_record.return_date.strftime('%Y-%m-%d %H:%M:%S')}。",
                message_type='borrow_request',
                scope='individual',
                borrow_request=borrow_request,
                status='published',
                published_at=timezone.now()
            )
            
            # 发送邮件通知（设备归还总是发送邮件通知）
            try:
                from .notification_utils import send_borrow_record_status_notification
                send_borrow_record_status_notification(borrow_record, 'borrowed', 'returned')
            except Exception as e:
                logger.error(f"发送归还邮件失败: {e}")
            
        except User.DoesNotExist:
            logger.error(f"找不到学生 {borrow_request.student.student_id} 对应的用户，无法发送归还消息")
        except Exception as e:
            logger.error(f"发送归还消息失败: {e}")
    
    def _send_borrow_success_notification(self, borrow_record):
        """发送设备借用成功消息通知"""
        try:
            from .models import Message, User, BorrowRequest
            
            # 获取学生对应的用户
            student_user = User.objects.get(user_id=borrow_record.student.student_id)
            
            # 查找相关的借用申请
            related_request = BorrowRequest.objects.filter(
                device=borrow_record.device,
                student=borrow_record.student,
                status='approved'
            ).first()
            
            # 创建借用成功通知消息
            message = Message.objects.create(
                sender=self.request.user,
                recipient=student_user,  # 私人消息，发送给申请的学生
                subject=f"设备借用成功 - {borrow_record.device.name}",
                content=f"您申请借用的设备 {borrow_record.device.name} 已成功借用。借用时间：{borrow_record.borrow_date.strftime('%Y-%m-%d %H:%M:%S')}，预期归还时间：{borrow_record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}。",
                message_type='borrow_request',
                scope='individual',
                borrow_request=related_request,
                status='published',
                published_at=timezone.now()
            )
            
            # 发送邮件通知（设备借用成功总是发送邮件通知）
            try:
                from .notification_utils import send_borrow_record_status_notification
                send_borrow_record_status_notification(borrow_record, 'pending', 'borrowed')
            except Exception as e:
                logger.error(f"发送借用成功邮件失败: {e}")
            
        except User.DoesNotExist:
            logger.error(f"找不到学生 {borrow_record.student.student_id} 对应的用户，无法发送借用成功消息")
        except Exception as e:
            logger.error(f"发送借用成功消息失败: {e}")

    def _teacher_can_manage_device_lab(self, user, device: Device) -> bool:
        """教师必须具备该设备实验室权限（write/admin）"""
        try:
            if user.is_superuser:
                return True

            user_roles = UserRole.objects.filter(user=user).select_related('role')
            role_names = [ur.role.name for ur in user_roles]
            is_admin = any(r in ['管理员', '超级管理员', 'admin'] for r in role_names)
            if is_admin:
                return True

            is_teacher = any(r in ['教师', 'teacher'] for r in role_names)
            if not is_teacher:
                return False

            teacher_obj = Teacher.objects.filter(teacher_id=user.user_id, status='normal').first()
            if not teacher_obj:
                return False

            assoc = TeacherLabAssociation.objects.filter(
                teacher=teacher_obj,
                lab=device.lab,
                permission_level__in=['write', 'admin']
            ).exists()
            return assoc
        except Exception:
            return False

    @action(detail=True, methods=['post'])
    def extend_direct(self, request, pk=None):
        """教师/管理员直接延长借用时间（不走申请）"""
        from datetime import timedelta

        borrow_record = self.get_object()
        user = request.user

        if borrow_record.status != 'borrowed':
            return Response({'error': '只有“已借出”的记录可以续借'}, status=status.HTTP_400_BAD_REQUEST)

        if borrow_record.expected_return_date < timezone.now():
            return Response({'error': '已逾期，无法续借，请先归还'}, status=status.HTTP_400_BAD_REQUEST)

        if borrow_record.renew_count >= 2:
            return Response({'error': '该记录已达到最大续借次数（2次）'}, status=status.HTTP_400_BAD_REQUEST)

        # 权限：管理员无限制；教师必须有实验室权限
        if not self._teacher_can_manage_device_lab(user, borrow_record.device):
            return Response({'error': '没有权限对该设备进行续借操作'}, status=status.HTTP_403_FORBIDDEN)

        requested_str = request.data.get('requested_expected_return_date')
        reason = request.data.get('reason')
        send_email = bool(request.data.get('send_email_notification', True))

        if not requested_str:
            return Response({'error': '必须提供requested_expected_return_date'}, status=status.HTTP_400_BAD_REQUEST)

        if not reason or not str(reason).strip():
            return Response({'error': '必须填写reason'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            from datetime import datetime
            requested_dt = datetime.fromisoformat(str(requested_str).replace('Z', '+00:00'))
        except Exception:
            return Response({'error': 'requested_expected_return_date格式错误'}, status=status.HTTP_400_BAD_REQUEST)

        if requested_dt <= borrow_record.expected_return_date:
            return Response({'error': '续借后的归还时间必须晚于当前预期归还时间'}, status=status.HTTP_400_BAD_REQUEST)

        if requested_dt - borrow_record.expected_return_date > timedelta(days=7):
            return Response({'error': '单次续借最多只能延长7天'}, status=status.HTTP_400_BAD_REQUEST)

        redis = get_redis_client()
        lock_key = f"lock:device:borrow:{borrow_record.device.device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            return Response({'error': '系统繁忙，请稍后重试'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        extension_obj = None
        try:
            from django.db import transaction
            with transaction.atomic():
                br = BorrowRecord.objects.select_for_update().get(record_id=borrow_record.record_id)
                if br.renew_count >= 2:
                    return Response({'error': '该记录已达到最大续借次数（2次）'}, status=status.HTTP_400_BAD_REQUEST)
                if br.expected_return_date < timezone.now():
                    return Response({'error': '已逾期，无法续借，请先归还'}, status=status.HTTP_400_BAD_REQUEST)

                original_dt = br.expected_return_date
                br.expected_return_date = requested_dt
                br.renew_count = br.renew_count + 1
                br.save(update_fields=['expected_return_date', 'renew_count', 'updated_at'])

                # 设备单容量时同步 current_expected_return_date
                device = Device.objects.select_for_update().get(device_id=br.device.device_id)
                capacity = _device_capacity(device)
                active_borrows = _count_active_borrows_for_update(device)
                _apply_device_borrow_state(
                    device,
                    borrowed_count=active_borrows,
                    capacity=capacity,
                    borrower=br.student,
                    borrow_date=br.borrow_date,
                    expected_return_date=br.expected_return_date,
                )

                # 创建审计记录（direct 类型，直接标记为 approved）
                teacher_obj = Teacher.objects.filter(teacher_id=user.user_id).first()
                extension_obj = BorrowExtensionRequest.objects.create(
                    borrow_record=br,
                    student=br.student,
                    teacher=teacher_obj,
                    processed_by=user,
                    request_type='direct',
                    original_expected_return_date=original_dt,
                    requested_expected_return_date=requested_dt,
                    reason=str(reason).strip(),
                    status='approved',
                    teacher_response='已直接延长借用时间',
                    response_date=timezone.now(),
                    send_email_notification=send_email,
                )
        finally:
            redis.release_lock(lock_key, lock_token)

        # 发送通知给学生
        try:
            student_user = User.objects.get(user_id=borrow_record.student.student_id)
            msg = Message.objects.create(
                sender=user,
                recipient=student_user,
                subject=f"借用已续借 - {borrow_record.device.name}",
                content=(
                    f"您的借用已被延长。设备：{borrow_record.device.name}。"
                    f"原预期归还：{borrow_record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}。"
                    f"新预期归还：{requested_dt.strftime('%Y-%m-%d %H:%M:%S')}。"
                    f"原因：{reason}。"
                ),
                message_type='reminder',
                scope='individual',
                status='published',
                published_at=timezone.now(),
                send_email=send_email,
            )
            if send_email:
                from .notification_utils import send_message_email_notification
                send_message_email_notification(msg)
        except Exception as e:
            logger.error(f"发送续借成功通知失败: {e}")

        serializer = BorrowRecordSerializer(BorrowRecord.objects.get(record_id=borrow_record.record_id))
        return Response({'success': True, 'borrow_record': serializer.data, 'extension_id': extension_obj.extension_id if extension_obj else None})
    
    @action(detail=True, methods=['post'])
    def return_device(self, request, pk=None):
        """归还设备"""
        borrow_record = self.get_object()
        if borrow_record.status != 'borrowed':
            return Response({'error': '该记录不是借用状态'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 获取归还日期和备注
        return_date_str = request.data.get('return_date')
        notes = request.data.get('notes', '')
        
        # 处理归还日期：统一转为“时区感知”的 datetime，避免 naive/aware 比较导致 500
        return_date = None
        if return_date_str:
            try:
                from django.utils.dateparse import parse_datetime, parse_date

                if isinstance(return_date_str, str):
                    s = return_date_str.strip()
                    # 兼容 "YYYY-MM-DD HH:MM:SS"（前端传 end-of-day）与 ISO 字符串
                    dt = parse_datetime(s) or parse_datetime(s.replace(' ', 'T'))
                    if dt is None:
                        d = parse_date(s[:10])
                        if d is not None:
                            from datetime import datetime
                            dt = datetime(d.year, d.month, d.day, 23, 59, 59)
                    return_date = dt
                else:
                    return_date = return_date_str
            except Exception:
                return_date = None

        if return_date is None:
            return_date = timezone.now()
        else:
            # 若为 naive，按当前时区补齐；若为 aware，转换到当前时区
            if timezone.is_naive(return_date):
                return_date = timezone.make_aware(return_date, timezone.get_current_timezone())
            return_date = timezone.localtime(return_date, timezone.get_current_timezone())
        
        # 计算是否逾期（统一 expected_return_date 到当前时区）
        expected_dt = borrow_record.expected_return_date
        if expected_dt is not None and timezone.is_naive(expected_dt):
            expected_dt = timezone.make_aware(expected_dt, timezone.get_current_timezone())
        if expected_dt is not None:
            expected_dt = timezone.localtime(expected_dt, timezone.get_current_timezone())

        was_overdue = bool(expected_dt and return_date > expected_dt)
        overdue_days = 0
        if was_overdue:
            # 计算逾期天数
            overdue_days = (return_date.date() - expected_dt.date()).days
        
        # 更新借用记录
        borrow_record.status = 'returned'
        borrow_record.return_date = return_date
        borrow_record.was_overdue = was_overdue
        borrow_record.overdue_days = overdue_days
        if notes:
            borrow_record.notes = notes
        borrow_record.save()
        
        redis = get_redis_client()
        lock_key = f"lock:device:borrow:{borrow_record.device.device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            return Response({'error': '系统繁忙，请稍后重试'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            from django.db import transaction
            with transaction.atomic():
                device = Device.objects.select_for_update().get(device_id=borrow_record.device.device_id)

                capacity = _device_capacity(device)
                remaining_borrows = _count_active_borrows_for_update(device)
                _apply_device_borrow_state(device, borrowed_count=remaining_borrows, capacity=capacity)
        finally:
            redis.release_lock(lock_key, lock_token)
        
        # 更新相关的借用申请状态为已归还
        from .models import BorrowRequest
        related_requests = BorrowRequest.objects.filter(
            device=device,
            student=borrow_record.student,
            status='approved'
        )
        for request in related_requests:
            request.status = 'returned'
            request.save()
            
            # 发送归还消息给学生（包含站内信和邮件）
            self._send_return_notification(request, borrow_record)
        
        # 返回更新后的记录
        serializer = BorrowRecordSerializer(borrow_record)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def overdue(self, request):
        """获取逾期借用记录"""
        now = timezone.now()
        overdue_records = BorrowRecord.objects.filter(
            status='borrowed',
            expected_return_date__lt=now
        )
        serializer = BorrowRecordSerializer(overdue_records, many=True)
        return Response(serializer.data)


class MaintenanceRecordViewSet(viewsets.ModelViewSet):
    """维护记录管理视图集"""
    queryset = MaintenanceRecord.objects.all()
    serializer_class = MaintenanceRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = MaintenanceRecord.objects.all()
        device_id = self.request.query_params.get('device_id')
        personnel = self.request.query_params.get('personnel')
        
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        if personnel:
            queryset = queryset.filter(personnel__icontains=personnel)
        
        return queryset.order_by('-maintenance_date')


class StatisticsViewSet(viewsets.ViewSet):
    """统计信息视图集"""
    permission_classes = [permissions.IsAuthenticated]
    
    @swagger_auto_schema(
        operation_summary="获取仪表板统计信息",
        operation_description="获取系统总体统计信息，包括学生数量、设备数量、借用情况等",
        responses={
            200: openapi.Response(
                description="统计信息",
                examples={
                    "application/json": {
                        "total_students": 150,
                        "total_devices": 200,
                        "total_labs": 5,
                        "borrowed_devices": 45,
                        "available_devices": 120,
                        "overdue_borrows": 3,
                        "maintenance_devices": 35
                    }
                }
            )
        },
        tags=['统计']
    )
    @action(detail=False, methods=['get'])
    def dashboard(self, request):
        """获取仪表板统计信息"""
        stats = {
            'total_students': Student.objects.count(),
            'total_devices': Device.objects.count(),
            'total_labs': Lab.objects.count(),
            'borrowed_devices': BorrowRecord.objects.filter(status='borrowed').count(),
            'available_devices': Device.objects.filter(status='available').count(),
            'overdue_borrows': BorrowRecord.objects.filter(
                status='borrowed',
                expected_return_date__lt=timezone.now()
            ).count(),
            'maintenance_devices': Device.objects.filter(status='maintenance').count(),
        }
        
        serializer = StatisticsSerializer(stats)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def device_status_distribution(self, request):
        """获取设备状态分布"""
        status_distribution = Device.objects.values('status').annotate(count=Count('status'))
        # 转换为前端期望的格式
        result = []
        for item in status_distribution:
            result.append({
                'status': item['status'],
                'count': item['count']
            })
        return Response(result)
    
    @action(detail=False, methods=['get'])
    def borrow_trends(self, request):
        """获取借用趋势"""
        from datetime import timedelta
        from django.db.models.functions import TruncDate

        days = int(request.query_params.get('days', 30))
        if days <= 0:
            days = 30

        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days - 1)

        trends_qs = (
            BorrowRecord.objects.filter(borrow_date__date__gte=start_date)
            .annotate(date=TruncDate('borrow_date'))
            .values('date')
            .annotate(count=Count('record_id'))
        )

        count_map = {item['date']: item['count'] for item in trends_qs}

        result = []
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            result.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'count': int(count_map.get(current_date, 0))
            })

        return Response(result)
    
    @action(detail=False, methods=['get'])
    def login_stats(self, request):
        """获取最近几日登录统计"""
        from datetime import timedelta
        days = int(request.query_params.get('days', 7))  # 默认最近7天
        
        # 计算开始日期
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days-1)
        
        # 获取每日登录统计
        login_stats = []
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            
            # 统计当天的登录次数
            login_count = LoginRecord.objects.filter(
                login_time__date=current_date
            ).count()
            
            # 统计当天登录的唯一用户数
            unique_users = LoginRecord.objects.filter(
                login_time__date=current_date
            ).values('user').distinct().count()
            
            login_stats.append({
                'date': current_date.strftime('%Y-%m-%d'),
                'login_count': login_count,
                'unique_users': unique_users
            })
        
        serializer = LoginStatsSerializer(login_stats, many=True)
        return Response(serializer.data)


class TeacherViewSet(SimpleUpdateResponseMixin, viewsets.ModelViewSet):
    """教师管理视图集"""
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer
    permission_classes = [IsAdminUser]  # 只有管理员可以管理教师

    def get_permissions(self):
        if getattr(self, 'action', None) == 'set_admin':
            permission_classes = [IsSuperUser]
        else:
            permission_classes = [IsAdminUser]

        return [permission() for permission in permission_classes]
    
    @swagger_auto_schema(
        operation_summary="获取教师列表",
        operation_description="获取所有教师信息，支持搜索和分页",
        manual_parameters=[
            openapi.Parameter('search', openapi.IN_QUERY, description="搜索关键词", type=openapi.TYPE_STRING),
            openapi.Parameter('status', openapi.IN_QUERY, description="教师状态", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="页码", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="每页数量", type=openapi.TYPE_INTEGER),
        ],
        responses={
            200: openapi.Response(
                description="教师列表",
                examples={
                    "application/json": {
                        "count": 10,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "id": 1,
                                "teacher_id": "T001",
                                "name": "张教授",
                                "gender": "male",
                                "department": "计算机科学",
                                "position": "教授",
                                "college_name": "计算机学院",
                                "is_active": True,
                                "approved_borrows": 15,
                                "pending_borrows": 3
                            }
                        ]
                    }
                }
            )
        },
        tags=['教师管理']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    def get_queryset(self):
        queryset = Teacher.objects.all()
        
        # 搜索功能
        search = self.request.query_params.get('search')
        status = self.request.query_params.get('status')
        
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(teacher_id__icontains=search) |
                Q(position__icontains=search)
            )
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['get'])
    def borrows(self, request, pk=None):
        """获取教师批准的借用记录"""
        teacher = self.get_object()
        
        # 获取该教师批准的借用记录
        borrow_records = BorrowRecord.objects.filter(
            registered_by__user_id=teacher.teacher_id
        ).order_by('-created_at')
        
        # 分页
        page = self.paginate_queryset(borrow_records)
        if page is not None:
            serializer = BorrowRecordSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = BorrowRecordSerializer(borrow_records, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """获取教师统计信息"""
        teacher = self.get_object()
        
        # 统计已批准的借用记录
        total_approved = BorrowRecord.objects.filter(
            registered_by__user_id=teacher.teacher_id,
            status='returned'
        ).count()
        
        # 统计待处理的借用记录
        total_pending = BorrowRecord.objects.filter(
            registered_by__user_id=teacher.teacher_id,
            status='borrowed'
        ).count()
        
        # 最近30天的活动
        from datetime import timedelta
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_activity = BorrowRecord.objects.filter(
            registered_by__user_id=teacher.teacher_id,
            created_at__gte=thirty_days_ago
        ).count()
        
        # 计算批准率
        total_records = BorrowRecord.objects.filter(
            registered_by__user_id=teacher.teacher_id
        ).count()
        approval_rate = (total_approved / total_records * 100) if total_records > 0 else 0
        
        return Response({
            'total_approved': total_approved,
            'total_pending': total_pending,
            'recent_activity': recent_activity,
            'approval_rate': round(approval_rate, 2)
        })
    
    @action(detail=True, methods=['put'])
    def status(self, request, pk=None):
        """更新教师状态"""
        teacher = self.get_object()
        
        is_active = request.data.get('is_active')
        new_status = request.data.get('status')
        reason = request.data.get('reason', '')
        
        # 记录旧状态
        old_status = teacher.status
        
        # 更新Teacher模型的状态
        if new_status and new_status in ['normal', 'frozen', 'banned']:
            teacher.status = new_status
            teacher.status_reason = reason
            teacher.status_changed_at = timezone.now()
            teacher.save()
            
            # 根据状态自动设置User的is_active
            # normal和frozen状态允许登录，banned状态禁止登录
            if new_status == 'banned':
                is_active = False
            else:
                is_active = True
        
        # 如果is_active没有被状态设置覆盖，使用请求中的值
        if is_active is None:
            is_active = request.data.get('is_active')
        
        # 更新对应的User模型的is_active状态
        if is_active is not None:
            # 尝试多种方式查找对应的User
            user = None
            try:
                # 方式1: 根据teacher_id查找
                user = User.objects.get(user_id=teacher.teacher_id)
            except User.DoesNotExist:
                try:
                    # 方式2: 根据name查找
                    user = User.objects.get(name=teacher.name)
                except User.DoesNotExist:
                    try:
                        # 方式3: 根据email查找
                        user = User.objects.get(email=teacher.email)
                    except User.DoesNotExist:
                        pass
            
            if user:
                user.is_active = is_active
                user.save()
                
                # 如果状态发生变化，发送站内信通知
                if old_status != new_status and user:
                    self._send_status_change_notification(request, user, old_status, new_status, reason)
            # 如果没有找到匹配的User，不报错，只更新Teacher状态
        
        serializer = TeacherSerializer(teacher)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def set_admin(self, request, pk=None):
        teacher = self.get_object()

        is_admin = request.data.get('is_admin', None)
        if is_admin is None:
            return Response({'error': '缺少参数 is_admin'}, status=status.HTTP_400_BAD_REQUEST)

        is_admin = bool(is_admin)

        try:
            user = User.objects.get(user_id=teacher.teacher_id)
        except User.DoesNotExist:
            return Response({'error': '该教师未绑定可登录账号，无法设置管理员'}, status=status.HTTP_400_BAD_REQUEST)

        admin_role, _ = Role.objects.get_or_create(
            name='管理员',
            defaults={'description': '系统管理权限'}
        )

        if is_admin:
            UserRole.objects.get_or_create(user=user, role=admin_role)
        else:
            UserRole.objects.filter(user=user, role=admin_role).delete()

        teacher_data = TeacherSerializer(teacher).data
        return Response({'success': True, 'is_admin': is_admin, 'teacher': teacher_data}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def set_login_password(self, request, pk=None):
        """管理员修改教师登录密码（或重置为默认密码）"""
        teacher = self.get_object()
        new_password = (request.data.get('new_password') or '').strip()
        reset_default = str(request.data.get('reset_default', '')).lower() in ['1', 'true', 'yes', 'on']

        if not new_password and not reset_default:
            return Response({'error': '请提供 new_password 或 reset_default=true'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_user = User.objects.get(user_id=teacher.teacher_id)
        except User.DoesNotExist:
            return Response({'error': '未找到该教师对应的登录账号'}, status=status.HTTP_404_NOT_FOUND)

        if reset_default:
            new_password = build_default_password(teacher.teacher_id)
        elif len(new_password) < 6:
            return Response({'error': '新密码长度至少 6 位'}, status=status.HTTP_400_BAD_REQUEST)

        target_user.set_password(new_password)
        target_user.save(update_fields=['password'])
        return Response({'message': '教师登录密码已更新'})
    
    def _send_status_change_notification(self, request, user, old_status, new_status, reason):
        """发送状态变更通知"""
        from datetime import timedelta
        
        status_display = {
            'normal': '正常',
            'frozen': '冻结',
            'banned': '禁止登录'
        }
        
        old_display = status_display.get(old_status, old_status)
        new_display = status_display.get(new_status, new_status)
        
        subject = f"账户状态变更通知"
        content = f"您的账户状态已从【{old_display}】变更为【{new_display}】。"
        
        if reason:
            content += f"\n\n变更原因：{reason}"
        
        if new_status == 'frozen':
            content += "\n\n注意：您的账户已被冻结，可以登录查看信息但无法进行借用等操作。"
        elif new_status == 'banned':
            content += "\n\n注意：您的账户已被禁止登录，请联系管理员。"
        elif new_status == 'normal':
            content += "\n\n您的账户已恢复正常，可以正常使用所有功能。"
        
        # 创建站内信
        Message.objects.create(
            sender=request.user,  # 发送者为当前操作的管理员
            recipient=user,
            subject=subject,
            content=content,
            message_type='system',
            scope='individual',
            expires_at=timezone.now() + timedelta(days=30)  # 30天后过期
        )
    
    def update(self, request, *args, **kwargs):
        """重写update方法，返回简单的成功响应"""
        return self._simple_update(request, '教师信息更新成功', *args, **kwargs)


class CollegeViewSet(SimpleUpdateResponseMixin, viewsets.ModelViewSet):
    """学院管理视图集"""
    queryset = College.objects.all()
    serializer_class = CollegeSerializer
    permission_classes = [IsAdminUser]  # 只有管理员可以管理学院
    
    @swagger_auto_schema(
        operation_summary="获取学院列表",
        operation_description="获取所有学院信息，支持搜索和分页",
        manual_parameters=[
            openapi.Parameter('search', openapi.IN_QUERY, description="搜索关键词", type=openapi.TYPE_STRING),
            openapi.Parameter('page', openapi.IN_QUERY, description="页码", type=openapi.TYPE_INTEGER),
            openapi.Parameter('page_size', openapi.IN_QUERY, description="每页数量", type=openapi.TYPE_INTEGER),
        ],
        responses={
            200: openapi.Response(
                description="学院列表",
                examples={
                    "application/json": {
                        "count": 5,
                        "next": None,
                        "previous": None,
                        "results": [
                            {
                                "id": 1,
                                "college_id": "CS001",
                                "name": "计算机学院",
                                "description": "计算机科学与技术学院",
                                "dean": "张教授",
                                "contact_phone": "010-12345678",
                                "contact_email": "cs@university.edu",
                                "address": "北京市海淀区",
                                "created_at": "2024-01-01T00:00:00Z",
                                "updated_at": "2024-01-01T00:00:00Z"
                            }
                        ]
                    }
                }
            )
        },
        tags=['学院管理']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="创建学院",
        operation_description="创建新的学院信息",
        request_body=CollegeSerializer,
        responses={
            201: openapi.Response(description="创建成功"),
            400: openapi.Response(description="请求参数错误")
        },
        tags=['学院管理']
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="获取学院详情",
        operation_description="根据ID获取学院详细信息",
        responses={
            200: openapi.Response(description="学院详情"),
            404: openapi.Response(description="学院不存在")
        },
        tags=['学院管理']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="更新学院信息",
        operation_description="更新指定学院的信息",
        request_body=CollegeSerializer,
        responses={
            200: openapi.Response(description="更新成功"),
            400: openapi.Response(description="请求参数错误"),
            404: openapi.Response(description="学院不存在")
        },
        tags=['学院管理']
    )
    def update(self, request, *args, **kwargs):
        """重写update方法，返回简单的成功响应"""
        return self._simple_update(request, '学院信息更新成功', *args, **kwargs)
    
    @swagger_auto_schema(
        operation_summary="删除学院",
        operation_description="删除指定的学院",
        responses={
            204: openapi.Response(description="删除成功"),
            404: openapi.Response(description="学院不存在")
        },
        tags=['学院管理']
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
    
    def get_queryset(self):
        queryset = College.objects.all()
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) | 
                Q(college_id__icontains=search) |
                Q(description__icontains=search)
            )
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def bulk_assign(self, request, pk=None):
        """批量导入成员到学院：将学生/教师的 college 字段批量绑定到当前学院"""
        college = self.get_object()

        entity_type = request.data.get('entity_type')
        identifiers = request.data.get('identifiers')

        if entity_type not in ['student', 'teacher']:
            return Response({'error': 'entity_type 仅支持 student/teacher'}, status=status.HTTP_400_BAD_REQUEST)

        if identifiers is None:
            return Response({'error': '必须提供 identifiers'}, status=status.HTTP_400_BAD_REQUEST)

        if isinstance(identifiers, str):
            raw = identifiers.replace('\r', '\n')
            for sep in [',', ';', '，', '；', '\t', ' ']:
                raw = raw.replace(sep, '\n')
            identifiers = [x.strip() for x in raw.split('\n') if x.strip()]

        if not isinstance(identifiers, list):
            return Response({'error': 'identifiers 必须为列表或字符串'}, status=status.HTTP_400_BAD_REQUEST)

        # 去重（保持顺序）
        seen = set()
        cleaned_ids = []
        for x in identifiers:
            x = str(x).strip()
            if not x or x in seen:
                continue
            seen.add(x)
            cleaned_ids.append(x)

        if not cleaned_ids:
            return Response({'error': 'identifiers 不能为空'}, status=status.HTTP_400_BAD_REQUEST)

        if len(cleaned_ids) > 2000:
            return Response({'error': '单次导入数量过大（最多2000条）'}, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()

        if entity_type == 'student':
            obj_qs = Student.objects.filter(student_id__in=cleaned_ids)
            obj_map = {o.student_id: o for o in obj_qs}
            found_ids = list(obj_map.keys())
            missing = [sid for sid in cleaned_ids if sid not in obj_map]

            to_update = []
            for sid in found_ids:
                obj = obj_map[sid]
                obj.college = college
                obj.updated_at = now
                to_update.append(obj)
            if to_update:
                Student.objects.bulk_update(to_update, ['college', 'updated_at'])

        else:
            obj_qs = Teacher.objects.filter(teacher_id__in=cleaned_ids)
            obj_map = {o.teacher_id: o for o in obj_qs}
            found_ids = list(obj_map.keys())
            missing = [tid for tid in cleaned_ids if tid not in obj_map]

            to_update = []
            for tid in found_ids:
                obj = obj_map[tid]
                obj.college = college
                obj.updated_at = now
                to_update.append(obj)
            if to_update:
                Teacher.objects.bulk_update(to_update, ['college', 'updated_at'])

        # 同步更新对应的 User.college（如果存在账号）
        if found_ids:
            User.objects.filter(user_id__in=found_ids).update(college=college, updated_at=now)

        return Response({
            'success': True,
            'entity_type': entity_type,
            'college_id': college.college_id,
            'input_count': len(cleaned_ids),
            'success_count': len(found_ids),
            'missing_count': len(missing),
            'missing': missing[:200],
        })


class TeacherLabAssociationViewSet(viewsets.ModelViewSet):
    """教师实验室关联管理视图集"""
    queryset = TeacherLabAssociation.objects.all()
    serializer_class = TeacherLabAssociationSerializer
    permission_classes = [IsAdminUser]  # 只有管理员可以管理关联
    
    def get_queryset(self):
        queryset = TeacherLabAssociation.objects.all()
        teacher_id = self.request.query_params.get('teacher')
        lab_id = self.request.query_params.get('lab')
        
        if teacher_id:
            queryset = queryset.filter(teacher_id=teacher_id)
        if lab_id:
            queryset = queryset.filter(lab_id=lab_id)
            
        return queryset.order_by('-created_at')


class BorrowRequestViewSet(viewsets.ModelViewSet):
    """借用申请管理视图集"""
    queryset = BorrowRequest.objects.all()
    serializer_class = BorrowRequestSerializer
    permission_classes = [permissions.IsAuthenticated, IsActiveAndNormal]  # 只有正常状态用户才能申请借用


    def get_queryset(self):
        queryset = BorrowRequest.objects.all()
        user = self.request.user
        
        # 根据用户角色过滤数据
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        if '学生' in role_names or 'student' in role_names:
            # 学生只能看到自己的申请
            try:
                student_obj = Student.objects.get(student_id=user.user_id)
                queryset = queryset.filter(student=student_obj)
            except Student.DoesNotExist:
                # 如果找不到对应的学生记录，返回空查询集
                queryset = queryset.none()
        elif '教师' in role_names or 'teacher' in role_names:
            # 教师只能看到分配给自己的申请
            try:
                teacher_obj = Teacher.objects.get(teacher_id=user.user_id)
                queryset = queryset.filter(teacher=teacher_obj)
            except Teacher.DoesNotExist:
                # 如果找不到对应的教师记录，返回空查询集
                queryset = queryset.none()
        # 管理员可以看到所有申请
        
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        search = (self.request.query_params.get('search') or '').strip()
        if search:
            q = (
                Q(student__name__icontains=search) |
                Q(student__student_id__icontains=search) |
                Q(device__name__icontains=search) |
                Q(device__model__icontains=search) |
                Q(borrow_time_tag__icontains=search)
            )

            # 申请号（request_id）支持：纯数字时精确匹配，否则按字符串包含（兼容）
            if str(search).isdigit():
                q = q | Q(request_id=int(search))
            else:
                q = q | Q(request_id__icontains=search)

            queryset = queryset.filter(q)
            
        return queryset.order_by('-request_date')
    
    def perform_update(self, serializer):
        """更新借用申请"""
        borrow_request = self.get_object()
        
        # 使用互斥锁检查是否可以编辑
        if not borrow_request.can_edit():
            from rest_framework import serializers
            raise serializers.ValidationError(f"申请状态为'{borrow_request.get_status_display()}'，无法编辑")
        
        serializer.save()
    
    def perform_destroy(self, instance):
        """删除借用申请"""
        # 使用互斥锁检查是否可以删除
        if not instance.can_delete():
            from rest_framework import serializers
            raise serializers.ValidationError(f"申请状态为'{instance.get_status_display()}'，无法删除")
        
        instance.delete()
    
    def perform_create(self, serializer):
        """创建借用申请时自动设置学生"""
        try:
            user = self.request.user
            
            # 获取申请数据
            device = serializer.validated_data.get('device')
            expected_borrow_date = serializer.validated_data.get('expected_borrow_date')
            expected_return_date = serializer.validated_data.get('expected_return_date')
            
            # 检查设备借用冲突
            if device and expected_borrow_date and expected_return_date:
                has_conflict, conflicting_requests = device.check_borrow_conflict(
                    expected_borrow_date, expected_return_date
                )
                
                if has_conflict:
                    # 简化的错误信息，直接基于设备状态
                    from rest_framework import serializers
                    if device.status == 'borrowed':
                        raise serializers.ValidationError(f'设备 {device.name} 当前已被借用，无法申请借用')
                    elif device.status == 'maintenance':
                        raise serializers.ValidationError(f'设备 {device.name} 正在维护中，无法申请借用')
                    elif device.status == 'damaged':
                        raise serializers.ValidationError(f'设备 {device.name} 已损坏，无法申请借用')
                    elif device.status == 'retired':
                        raise serializers.ValidationError(f'设备 {device.name} 已退役，无法申请借用')
                    else:
                        raise serializers.ValidationError(f'设备 {device.name} 当前不可用，无法申请借用')
            
            # 优先按 Student 记录绑定（不依赖 UserRole，避免“学生角色缺失 -> student_id 为空”）
            student_obj = Student.objects.filter(student_id=user.user_id).first()
            if student_obj:
                # 自愈：补齐学生角色，保证权限显示和后续逻辑一致
                try:
                    student_role, _ = Role.objects.get_or_create(
                        name='学生',
                        defaults={'description': '学生用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=student_role)
                except Exception:
                    pass

                borrow_request = serializer.save(student=student_obj)
                self._send_borrow_request_message(borrow_request)
                return borrow_request

            # 非学生用户，需要手动指定学生（例如管理员代申请）
            borrow_request = serializer.save()
            self._send_borrow_request_message(borrow_request)
            return borrow_request
                
        except Exception as e:
            from rest_framework import serializers
            raise serializers.ValidationError(f'创建借用申请失败: {str(e)}')
    
    def create(self, request, *args, **kwargs):
        """重写create方法，根据send_email_notification参数返回不同的响应"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        borrow_request = self.perform_create(serializer)
        
        # 如果请求了发送邮件，返回邮件发送状态
        send_email_notification = request.data.get('send_email_notification', False)
        if send_email_notification:
            # 查找相关的消息记录
            from .models import Message
            try:
                message = Message.objects.filter(
                    borrow_request=borrow_request,
                    send_email=True
                ).first()
                
                email_sent = message.email_sent if message else False
                email_sent_at = message.email_sent_at if message else None
                
                return Response({
                    'success': True,
                    'message': '借用申请提交成功',
                    'email_sent': email_sent,
                    'email_sent_at': email_sent_at,
                    'request_id': borrow_request.request_id,
                    'device_name': borrow_request.device.name,
                    'teacher_name': borrow_request.teacher.name if borrow_request.teacher else None,
                    'student_name': borrow_request.student.name
                }, status=status.HTTP_201_CREATED)
            except Exception as e:
                # 如果查找消息失败，仍然返回成功响应
                return Response({
                    'success': True,
                    'message': '借用申请提交成功',
                    'email_sent': False,
                    'email_sent_at': None,
                    'request_id': borrow_request.request_id,
                    'device_name': borrow_request.device.name,
                    'teacher_name': borrow_request.teacher.name if borrow_request.teacher else None,
                    'student_name': borrow_request.student.name
                }, status=status.HTTP_201_CREATED)
        else:
            # 如果没有发送邮件，返回完整的借用申请对象
            serializer = self.get_serializer(borrow_request)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def _send_borrow_request_message(self, borrow_request):
        """发送借用申请消息"""
        try:
            from .models import Message, User
            
            # 获取学生对应的用户
            try:
                student_user = User.objects.get(user_id=borrow_request.student.student_id)
            except User.DoesNotExist:
                logger.error(f"找不到学生 {borrow_request.student.student_id} 对应的用户")
                return
            
            # 获取教师对应的用户
            teacher_user = None
            if borrow_request.teacher:
                try:
                    teacher_user = User.objects.get(user_id=borrow_request.teacher.teacher_id)
                except User.DoesNotExist:
                    logger.error(f"找不到教师 {borrow_request.teacher.teacher_id} 对应的用户")
                    # 如果找不到教师用户，不创建消息
                    return
            
            # 确保teacher_user不为None
            if not teacher_user:
                logger.error(f"教师用户为空，无法创建借用申请消息")
                return
            
            # 创建借用申请消息
            message_content = f"学生请求借用设备，借用日期：{borrow_request.expected_borrow_date.strftime('%Y-%m-%d %H:%M:%S')}，归还日期：{borrow_request.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}，用途：{borrow_request.purpose}"
            
            message = Message.objects.create(
                sender=student_user,  # 发送者是学生
                recipient=teacher_user,  # 接收者是负责教师
                subject="设备借用请求",
                content=message_content,
                message_type='borrow_request',
                scope='individual',
                borrow_request=borrow_request,
                status='published',
                published_at=timezone.now(),
                send_email=borrow_request.send_email_notification,  # 设置邮件发送选项
                email_sent=False,  # 初始状态为未发送
                email_sent_at=None,  # 初始状态为未发送
                expires_at=timezone.now() + timezone.timedelta(days=30)  # 30天后过期
            )
            
            # 如果选择了发送邮件通知，发送邮件给教师和学生
            if borrow_request.send_email_notification:
                email_sent_count = 0
                
                if teacher_user:
                    from .notification_utils import send_borrow_request_notification_to_teacher
                    if send_borrow_request_notification_to_teacher(borrow_request, teacher_user):
                        email_sent_count += 1
                
                # 发送确认邮件给学生
                from .notification_utils import send_borrow_request_confirmation_to_student
                if send_borrow_request_confirmation_to_student(borrow_request, student_user):
                    email_sent_count += 1
                
                # 更新消息的邮件发送状态（只有当至少有一封邮件发送成功时才标记为已发送）
                if email_sent_count > 0:
                    message.email_sent = True
                    message.email_sent_at = timezone.now()
                    message.save(update_fields=['email_sent', 'email_sent_at'])
                
        except Exception as e:
            logger.error(f"发送借用申请消息失败: {e}")
    
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """批准借用申请"""
        borrow_request = self.get_object()
        
        # 使用互斥锁检查状态变更
        can_change, error_message = borrow_request.can_change_status('approved')
        if not can_change:
            return Response({'error': error_message}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查权限
        user = request.user
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        if not (user.is_superuser or '管理员' in role_names or 'admin' in role_names or 
                '教师' in role_names or 'teacher' in role_names):
            return Response({'error': '没有权限处理借用申请'}, status=status.HTTP_403_FORBIDDEN)
        
        redis = get_redis_client()
        lock_key = f"lock:device:borrow:{borrow_request.device.device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            return Response({'error': '系统繁忙，请稍后重试'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            from django.db import transaction

            auto_rejected_requests = []
            auto_reject_reason = '设备已被其他申请人借用'

            with transaction.atomic():
                device = Device.objects.select_for_update().get(device_id=borrow_request.device.device_id)

                capacity = _device_capacity(device)
                active_borrows = _count_active_borrows_for_update(device)

                if active_borrows >= capacity:
                    return Response({'error': '设备数量不足，无法批准借用'}, status=status.HTTP_400_BAD_REQUEST)

                borrow_request.status = 'approved'
                borrow_request.teacher_response = request.data.get('response', '申请已批准')
                borrow_request.response_date = timezone.now()

                # 获取邮件发送选项（默认为True）
                send_email = request.data.get('send_email_notification', True)
                borrow_request.send_email_notification = send_email

                # 生成时间标签
                borrow_time_tag = f"BR-{borrow_request.request_id}-{borrow_request.student.student_id}-{device.device_id}"
                borrow_request.borrow_time_tag = borrow_time_tag

                borrow_request.save()

                # 创建借用记录
                BorrowRecord.objects.create(
                    device=device,
                    student=borrow_request.student,
                    registered_by=user,
                    borrow_date=borrow_request.expected_borrow_date,
                    expected_return_date=borrow_request.expected_return_date,
                    status='borrowed',
                    notes=f"通过借用申请 #{borrow_request.request_id} 创建"
                )

                _apply_device_borrow_state(
                    device,
                    borrowed_count=active_borrows + 1,
                    capacity=capacity,
                    borrower=borrow_request.student,
                    borrow_date=borrow_request.expected_borrow_date,
                    expected_return_date=borrow_request.expected_return_date,
                )

                # 若设备容量已满，则自动拒绝同设备、时间段重叠的其他待处理申请
                #（避免两个学生同一时间段申请同一设备，批准一个后另一个仍挂起）
                borrowed_after = active_borrows + 1
                if borrowed_after >= capacity:
                    overlap_q = Q(
                        expected_borrow_date__lt=borrow_request.expected_return_date,
                        expected_return_date__gt=borrow_request.expected_borrow_date,
                    )
                    conflicting_qs = (
                        BorrowRequest.objects.select_for_update()
                        .filter(device=device, status='pending')
                        .filter(overlap_q)
                        .exclude(pk=borrow_request.pk)
                    )

                    now = timezone.now()
                    for other_req in conflicting_qs:
                        other_req.status = 'rejected'
                        other_req.teacher_response = f"申请已拒绝。拒绝原因：{auto_reject_reason}"
                        other_req.response_date = now
                        other_req.save(update_fields=['status', 'teacher_response', 'response_date', 'updated_at'])
                        auto_rejected_requests.append(other_req)

            # 发送批准通知消息给学生（私人消息）
            message = None
            try:
                student_user = User.objects.get(user_id=borrow_request.student.student_id)
                message = Message.objects.create(
                    sender=user,
                    recipient=student_user,  # 私人消息，发送给申请的学生
                    subject=f"借用申请已批准 - {borrow_request.device.name}",
                    content=f"您的借用申请已获得批准。设备：{borrow_request.device.name}，借用时间：{borrow_request.expected_borrow_date}，归还时间：{borrow_request.expected_return_date}。教师回复：{borrow_request.teacher_response}",
                    message_type='borrow_request',
                    scope='individual',
                    borrow_request=borrow_request,
                    status='published',
                    published_at=timezone.now(),
                    send_email=borrow_request.send_email_notification,
                    email_sent=False,
                    email_sent_at=None,
                    expires_at=timezone.now() + timezone.timedelta(days=30)
                )
            except User.DoesNotExist:
                logger.error(f"找不到学生 {borrow_request.student.student_id} 对应的用户，无法发送私人消息")

            # 发送邮件通知（如果选择了发送邮件）
            if borrow_request.send_email_notification:
                try:
                    from .notification_utils import send_borrow_request_notification
                    send_borrow_request_notification(borrow_request, 'approved', borrow_request.teacher_response)

                    if message:
                        message.email_sent = True
                        message.email_sent_at = timezone.now()
                        message.save(update_fields=['email_sent', 'email_sent_at'])
                except Exception as e:
                    logger.error(f"发送批准邮件失败: {e}")

            # 对自动拒绝的申请发送通知（站内信 + 可选邮件）
            if auto_rejected_requests:
                try:
                    from .notification_utils import send_borrow_request_notification

                    for other_req in auto_rejected_requests:
                        try:
                            other_student_user = User.objects.get(user_id=other_req.student.student_id)
                        except User.DoesNotExist:
                            logger.error(
                                f"找不到学生 {other_req.student.student_id} 对应的用户，无法发送自动拒绝通知"
                            )
                            continue

                        other_msg = Message.objects.create(
                            sender=user,
                            recipient=other_student_user,
                            subject=f"借用申请已拒绝 - {other_req.device.name}",
                            content=(
                                f"很抱歉，您的借用申请未能获得批准。设备：{other_req.device.name}，"
                                f"拒绝原因：{other_req.teacher_response}。"
                            ),
                            message_type='borrow_request',
                            scope='individual',
                            borrow_request=other_req,
                            status='published',
                            published_at=timezone.now(),
                            send_email=other_req.send_email_notification,
                            email_sent=False,
                            email_sent_at=None,
                            expires_at=timezone.now() + timezone.timedelta(days=30),
                        )

                        if other_req.send_email_notification:
                            try:
                                send_borrow_request_notification(other_req, 'rejected', other_req.teacher_response)
                                other_msg.email_sent = True
                                other_msg.email_sent_at = timezone.now()
                                other_msg.save(update_fields=['email_sent', 'email_sent_at'])
                            except Exception as e:
                                logger.error(f"发送自动拒绝邮件失败: {e}")
                except Exception as e:
                    logger.error(f"处理自动拒绝通知失败: {e}")

            serializer = BorrowRequestSerializer(borrow_request)
            return Response(serializer.data)
        finally:
            redis.release_lock(lock_key, lock_token)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """拒绝借用申请"""
        borrow_request = self.get_object()
        
        # 使用互斥锁检查状态变更
        can_change, error_message = borrow_request.can_change_status('rejected')
        if not can_change:
            return Response({'error': error_message}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查权限
        user = request.user
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        if not (user.is_superuser or '管理员' in role_names or 'admin' in role_names or 
                '教师' in role_names or 'teacher' in role_names):
            return Response({'error': '没有权限处理借用申请'}, status=status.HTTP_403_FORBIDDEN)
        
        borrow_request.status = 'rejected'
        reject_reason = request.data.get('reject_reason', '')
        if reject_reason:
            borrow_request.teacher_response = f"申请已拒绝。拒绝原因：{reject_reason}"
        else:
            borrow_request.teacher_response = '申请已拒绝'
        borrow_request.response_date = timezone.now()
        
        # 获取邮件发送选项（默认为True）
        send_email = request.data.get('send_email_notification', True)
        borrow_request.send_email_notification = send_email
        
        borrow_request.save()
        
        # 发送拒绝通知消息给学生（私人消息）
        try:
            # 获取学生对应的用户
            student_user = User.objects.get(user_id=borrow_request.student.student_id)
            
            message = Message.objects.create(
                sender=user,
                recipient=student_user,  # 私人消息，发送给申请的学生
                subject=f"借用申请已拒绝 - {borrow_request.device.name}",
                content=f"很抱歉，您的借用申请未能获得批准。设备：{borrow_request.device.name}，拒绝原因：{borrow_request.teacher_response}。",
                message_type='borrow_request',
                scope='individual',
                borrow_request=borrow_request,
                status='published',
                published_at=timezone.now(),
                send_email=borrow_request.send_email_notification,  # 设置邮件发送选项
                email_sent=False,  # 初始状态为未发送
                email_sent_at=None,  # 初始状态为未发送
                expires_at=timezone.now() + timezone.timedelta(days=30)  # 30天后过期
            )
        except User.DoesNotExist:
            # 如果找不到学生用户，记录错误但不影响主要流程
            logger.error(f"找不到学生 {borrow_request.student.student_id} 对应的用户，无法发送私人消息")
        
        # 发送邮件通知（如果选择了发送邮件）
        if borrow_request.send_email_notification:
            try:
                from .notification_utils import send_borrow_request_notification
                send_borrow_request_notification(borrow_request, 'rejected', borrow_request.teacher_response)
                
                # 更新消息的邮件发送状态
                if 'message' in locals():
                    message.email_sent = True
                    message.email_sent_at = timezone.now()
                    message.save(update_fields=['email_sent', 'email_sent_at'])
            except Exception as e:
                logger.error(f"发送拒绝邮件失败: {e}")
        
        serializer = BorrowRequestSerializer(borrow_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """取消借用申请"""
        borrow_request = self.get_object()
        
        # 使用互斥锁检查状态变更
        can_change, error_message = borrow_request.can_change_status('cancelled')
        if not can_change:
            return Response({'error': error_message}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查权限：只有申请学生本人可以取消
        user = request.user
        try:
            student_obj = Student.objects.get(student_id=user.user_id)
            if borrow_request.student != student_obj:
                return Response({'error': '只能取消自己的申请'}, status=status.HTTP_403_FORBIDDEN)
        except Student.DoesNotExist:
            return Response({'error': '找不到对应的学生记录'}, status=status.HTTP_403_FORBIDDEN)
        
        borrow_request.status = 'cancelled'
        borrow_request.teacher_response = '申请已取消'
        borrow_request.response_date = timezone.now()
        borrow_request.save()
        
        # 发送取消通知邮件给教师（如果申请时选择了邮件通知）
        if borrow_request.send_email_notification and borrow_request.teacher:
            try:
                from .models import User
                teacher_user = User.objects.get(user_id=borrow_request.teacher.teacher_id)
                from .notification_utils import send_borrow_request_notification
                send_borrow_request_notification(borrow_request, 'cancelled', '申请已取消')
                
                # 同时发送邮件给学生确认取消
                student_user = User.objects.get(user_id=borrow_request.student.student_id)
                from .notification_utils import send_borrow_request_notification
                send_borrow_request_notification(borrow_request, 'cancelled', '申请已取消')
                
            except Exception as e:
                logger.error(f"发送取消申请邮件失败: {e}")
        
        # 创建取消通知消息给教师
        if borrow_request.teacher:
            try:
                from .models import User
                teacher_user = User.objects.get(user_id=borrow_request.teacher.teacher_id)
                
                message = Message.objects.create(
                    sender=user,
                    recipient=teacher_user,
                    subject=f"借用申请已取消 - {borrow_request.device.name}",
                    content=f"学生 {borrow_request.student.name} 取消了借用申请。设备：{borrow_request.device.name}，申请ID：#{borrow_request.request_id}。",
                    message_type='borrow_request',
                    scope='individual',
                    borrow_request=borrow_request,
                    status='published',
                    published_at=timezone.now(),
                    send_email=borrow_request.send_email_notification,
                    email_sent=False,
                    email_sent_at=None,
                    expires_at=timezone.now() + timezone.timedelta(days=30)
                )
                
                # 如果选择了邮件通知，发送邮件
                if borrow_request.send_email_notification:
                    message.email_sent = True
                    message.email_sent_at = timezone.now()
                    message.save(update_fields=['email_sent', 'email_sent_at'])
                    
            except Exception as e:
                logger.error(f"发送取消申请消息失败: {e}")
        
        serializer = BorrowRequestSerializer(borrow_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def return_device(self, request, pk=None):
        """归还设备（标记申请为已归还）"""
        borrow_request = self.get_object()
        
        # 使用互斥锁检查状态变更
        can_change, error_message = borrow_request.can_change_status('returned')
        if not can_change:
            return Response({'error': error_message}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查权限：只有教师和管理员可以标记归还
        user = request.user
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        if not (user.is_superuser or '管理员' in role_names or 'admin' in role_names or 
                '教师' in role_names or 'teacher' in role_names):
            return Response({'error': '没有权限标记设备归还'}, status=status.HTTP_403_FORBIDDEN)
        
        redis = get_redis_client()
        lock_key = f"lock:device:borrow:{borrow_request.device.device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            return Response({'error': '系统繁忙，请稍后重试'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            from django.db import transaction

            with transaction.atomic():
                device = Device.objects.select_for_update().get(device_id=borrow_request.device.device_id)

                borrow_request.status = 'returned'
                borrow_request.teacher_response = request.data.get('response', '设备已归还')
                borrow_request.response_date = timezone.now()
                borrow_request.save()

                # 更新相关的借用记录状态
                related_records = BorrowRecord.objects.select_for_update().filter(
                    device=device,
                    student=borrow_request.student,
                    status='borrowed'
                )
                for record in related_records:
                    record.status = 'returned'
                    record.return_date = timezone.now()
                    record.save()

                capacity = _device_capacity(device)
                remaining_borrows = _count_active_borrows_for_update(device)
                _apply_device_borrow_state(device, borrowed_count=remaining_borrows, capacity=capacity)

            # 发送归还通知消息给学生
            message = None
            try:
                student_user = User.objects.get(user_id=borrow_request.student.student_id)
                message = Message.objects.create(
                    sender=user,
                    recipient=student_user,
                    subject=f"设备已归还 - {borrow_request.device.name}",
                    content=f"您借用的设备 {borrow_request.device.name} 已成功归还。归还时间：{timezone.now().strftime('%Y-%m-%d %H:%M:%S')}。",
                    message_type='borrow_request',
                    scope='individual',
                    borrow_request=borrow_request,
                    status='published',
                    published_at=timezone.now(),
                    send_email=borrow_request.send_email_notification,
                    email_sent=False,
                    email_sent_at=None,
                    expires_at=timezone.now() + timezone.timedelta(days=30)
                )

                if borrow_request.send_email_notification:
                    try:
                        from .notification_utils import send_borrow_request_notification
                        send_borrow_request_notification(borrow_request, 'returned', borrow_request.teacher_response)

                        if message:
                            message.email_sent = True
                            message.email_sent_at = timezone.now()
                            message.save(update_fields=['email_sent', 'email_sent_at'])
                    except Exception as e:
                        logger.error(f"发送归还邮件失败: {e}")
            except Exception as e:
                logger.error(f"发送归还消息失败: {e}")

            serializer = BorrowRequestSerializer(borrow_request)
            return Response(serializer.data)
        finally:
            redis.release_lock(lock_key, lock_token)
    
    @action(detail=True, methods=['get'])
    def status_info(self, request, pk=None):
        """获取申请状态信息和互斥锁信息"""
        borrow_request = self.get_object()
        
        # 获取所有可能的状态转换
        valid_transitions = {
            'pending': ['approved', 'rejected', 'cancelled'],
            'approved': ['returned'],
            'rejected': [],
            'cancelled': [],
            'returned': []
        }
        
        current_status = borrow_request.status
        possible_transitions = valid_transitions.get(current_status, [])
        
        status_info = {
            'current_status': current_status,
            'current_status_display': borrow_request.get_status_display(),
            'is_final_state': borrow_request.is_final_state(),
            'is_processed_state': borrow_request.is_processed_state(),
            'can_edit': borrow_request.can_edit(),
            'can_delete': borrow_request.can_delete(),
            'possible_transitions': possible_transitions,
            'transition_display': {
                transition: borrow_request._get_status_display(transition)
                for transition in possible_transitions
            }
        }
        
        return Response(status_info)


class BorrowExtensionRequestViewSet(viewsets.ModelViewSet):
    """续借申请视图集"""

    queryset = BorrowExtensionRequest.objects.all()
    serializer_class = BorrowExtensionRequestSerializer
    permission_classes = [permissions.IsAuthenticated, IsActiveAndNormal]

    def get_queryset(self):
        user = self.request.user
        qs = BorrowExtensionRequest.objects.all()

        # 管理员可以看所有
        if user.is_superuser:
            return qs.order_by('-request_date')

        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [ur.role.name for ur in user_roles]

        if any(r in ['管理员', '超级管理员', 'admin'] for r in role_names):
            return qs.order_by('-request_date')

        if any(r in ['教师', 'teacher'] for r in role_names):
            teacher_obj = Teacher.objects.filter(teacher_id=user.user_id).first()
            if teacher_obj:
                # 教师仅能看自己可处理范围：关联设备实验室
                lab_ids = TeacherLabAssociation.objects.filter(
                    teacher=teacher_obj,
                    permission_level__in=['write', 'admin']
                ).values_list('lab_id', flat=True)
                return qs.filter(borrow_record__device__lab_id__in=lab_ids).order_by('-request_date')
            return qs.none()

        # 学生仅看自己的
        student_obj = Student.objects.filter(student_id=user.user_id).first()
        if not student_obj:
            return qs.none()
        return qs.filter(student=student_obj).order_by('-request_date')

    def perform_create(self, serializer):
        user = self.request.user
        student_obj = Student.objects.filter(student_id=user.user_id).first()
        if not student_obj:
            from rest_framework import serializers as drf_serializers
            raise drf_serializers.ValidationError('只有学生可以发起续借申请')

        borrow_record = serializer.validated_data.get('borrow_record')

        # 选择教师：沿用借用申请的“设备所属实验室教师”概念
        teacher_id = self.request.data.get('teacher')
        teacher_obj = None
        if teacher_id:
            teacher_obj = Teacher.objects.filter(id=teacher_id).first()

        extension = serializer.save(
            student=student_obj,
            teacher=teacher_obj,
            request_type='apply',
            original_expected_return_date=borrow_record.expected_return_date,
            send_email_notification=bool(self.request.data.get('send_email_notification', True)),
        )

        # 通知教师（站内信，可选邮件）
        try:
            if teacher_obj:
                teacher_user = User.objects.get(user_id=teacher_obj.teacher_id)
                msg = Message.objects.create(
                    sender=user,
                    recipient=teacher_user,
                    subject=f"续借申请 - {borrow_record.device.name}",
                    content=(
                        f"学生申请续借。设备：{borrow_record.device.name}。"
                        f"原预期归还：{borrow_record.expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}，"
                        f"申请归还：{extension.requested_expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}。"
                        f"原因：{extension.reason}。"
                    ),
                    message_type='reminder',
                    scope='individual',
                    status='published',
                    published_at=timezone.now(),
                    send_email=extension.send_email_notification,
                )
                if extension.send_email_notification:
                    from .notification_utils import send_message_email_notification
                    send_message_email_notification(msg)
        except Exception as e:
            logger.error(f"发送续借申请通知失败: {e}")

        return extension

    def _teacher_can_manage_device_lab(self, user, device: Device) -> bool:
        if user.is_superuser:
            return True

        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [ur.role.name for ur in user_roles]
        if any(r in ['管理员', '超级管理员', 'admin'] for r in role_names):
            return True

        if not any(r in ['教师', 'teacher'] for r in role_names):
            return False

        teacher_obj = Teacher.objects.filter(teacher_id=user.user_id, status='normal').first()
        if not teacher_obj:
            return False

        return TeacherLabAssociation.objects.filter(
            teacher=teacher_obj,
            lab=device.lab,
            permission_level__in=['write', 'admin']
        ).exists()

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        from datetime import timedelta

        extension = self.get_object()
        user = request.user

        if extension.status != 'pending':
            return Response({'error': '该申请已处理，无法再次审批'}, status=status.HTTP_400_BAD_REQUEST)

        br = extension.borrow_record
        if br.status != 'borrowed':
            return Response({'error': '借用记录不是“已借出”状态，无法续借'}, status=status.HTTP_400_BAD_REQUEST)

        if br.expected_return_date < timezone.now():
            return Response({'error': '已逾期，无法续借，请先归还'}, status=status.HTTP_400_BAD_REQUEST)

        if br.renew_count >= 2:
            return Response({'error': '该记录已达到最大续借次数（2次）'}, status=status.HTTP_400_BAD_REQUEST)

        if extension.requested_expected_return_date - br.expected_return_date > timedelta(days=7):
            return Response({'error': '单次续借最多只能延长7天'}, status=status.HTTP_400_BAD_REQUEST)

        if not self._teacher_can_manage_device_lab(user, br.device):
            return Response({'error': '没有权限处理该设备的续借申请'}, status=status.HTTP_403_FORBIDDEN)

        response_text = request.data.get('response', '续借申请已批准')
        send_email = bool(request.data.get('send_email_notification', extension.send_email_notification))

        redis = get_redis_client()
        lock_key = f"lock:device:borrow:{br.device.device_id}"
        lock_token = redis.acquire_lock(lock_key, ttl_seconds=15, wait_timeout_seconds=3)
        if not lock_token:
            return Response({'error': '系统繁忙，请稍后重试'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            from django.db import transaction
            with transaction.atomic():
                br_locked = BorrowRecord.objects.select_for_update().get(record_id=br.record_id)
                if br_locked.expected_return_date < timezone.now():
                    return Response({'error': '已逾期，无法续借，请先归还'}, status=status.HTTP_400_BAD_REQUEST)
                if br_locked.renew_count >= 2:
                    return Response({'error': '该记录已达到最大续借次数（2次）'}, status=status.HTTP_400_BAD_REQUEST)

                br_locked.expected_return_date = extension.requested_expected_return_date
                br_locked.renew_count = br_locked.renew_count + 1
                br_locked.save(update_fields=['expected_return_date', 'renew_count', 'updated_at'])

                extension.status = 'approved'
                extension.teacher_response = response_text
                extension.response_date = timezone.now()
                extension.processed_by = user
                extension.send_email_notification = send_email
                extension.save(update_fields=['status', 'teacher_response', 'response_date', 'processed_by', 'send_email_notification', 'updated_at'])

                # 同步设备 current_expected_return_date
                device = Device.objects.select_for_update().get(device_id=br_locked.device.device_id)
                capacity = _device_capacity(device)
                active_borrows = _count_active_borrows_for_update(device)
                _apply_device_borrow_state(
                    device,
                    borrowed_count=active_borrows,
                    capacity=capacity,
                    borrower=br_locked.student,
                    borrow_date=br_locked.borrow_date,
                    expected_return_date=br_locked.expected_return_date,
                )
        finally:
            redis.release_lock(lock_key, lock_token)

        # 通知学生
        try:
            student_user = User.objects.get(user_id=extension.student.student_id)
            msg = Message.objects.create(
                sender=user,
                recipient=student_user,
                subject=f"续借申请已批准 - {br.device.name}",
                content=(
                    f"您的续借申请已批准。设备：{br.device.name}。"
                    f"新预期归还：{extension.requested_expected_return_date.strftime('%Y-%m-%d %H:%M:%S')}。"
                    f"教师回复：{response_text}。"
                ),
                message_type='reminder',
                scope='individual',
                status='published',
                published_at=timezone.now(),
                send_email=send_email,
            )
            if send_email:
                from .notification_utils import send_message_email_notification
                send_message_email_notification(msg)
        except Exception as e:
            logger.error(f"发送续借批准通知失败: {e}")

        return Response({'success': True, 'message': '续借申请已批准'})

    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        extension = self.get_object()
        user = request.user

        if extension.status != 'pending':
            return Response({'error': '该申请已处理，无法再次处理'}, status=status.HTTP_400_BAD_REQUEST)

        if not self._teacher_can_manage_device_lab(user, extension.borrow_record.device):
            return Response({'error': '没有权限处理该设备的续借申请'}, status=status.HTTP_403_FORBIDDEN)

        response_text = request.data.get('response', '续借申请已拒绝')
        send_email = bool(request.data.get('send_email_notification', extension.send_email_notification))

        extension.status = 'rejected'
        extension.teacher_response = response_text
        extension.response_date = timezone.now()
        extension.processed_by = user
        extension.send_email_notification = send_email
        extension.save(update_fields=['status', 'teacher_response', 'response_date', 'processed_by', 'send_email_notification', 'updated_at'])

        try:
            student_user = User.objects.get(user_id=extension.student.student_id)
            msg = Message.objects.create(
                sender=user,
                recipient=student_user,
                subject=f"续借申请已拒绝 - {extension.borrow_record.device.name}",
                content=f"您的续借申请已被拒绝。教师回复：{response_text}。",
                message_type='reminder',
                scope='individual',
                status='published',
                published_at=timezone.now(),
                send_email=send_email,
            )
            if send_email:
                from .notification_utils import send_message_email_notification
                send_message_email_notification(msg)
        except Exception as e:
            logger.error(f"发送续借拒绝通知失败: {e}")

        return Response({'success': True, 'message': '续借申请已拒绝'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        extension = self.get_object()
        user = request.user

        if extension.status != 'pending':
            return Response({'error': '该申请已处理，无法取消'}, status=status.HTTP_400_BAD_REQUEST)

        # 只有学生本人可取消
        if extension.student.student_id != user.user_id:
            return Response({'error': '没有权限取消该申请'}, status=status.HTTP_403_FORBIDDEN)

        extension.status = 'cancelled'
        extension.response_date = timezone.now()
        extension.processed_by = user
        extension.save(update_fields=['status', 'response_date', 'processed_by', 'updated_at'])
        return Response({'success': True, 'message': '续借申请已取消'})


class MessageViewSet(viewsets.ModelViewSet):
    """统一消息管理视图集（包含通知和站内信）"""
    queryset = Message.objects.all()
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated, IsNotBanned]  # 禁止登录用户无法发送消息
    pagination_class = QueryPageSizePagination
    
    def get_queryset(self):
        """根据用户角色和消息范围返回不同的消息列表"""
        user = self.request.user
        
        # 检查用户是否为管理员或教师
        is_admin_or_teacher = self._is_admin_or_teacher(user)
        
        # 获取范围参数
        scope = self.request.query_params.get('scope')
        sent = self.request.query_params.get('sent')  # 是否只查看已发送的消息
        
        # 构建基础查询条件
        base_conditions = Q()
        
        if is_admin_or_teacher:
            # 检查是否为管理员
            is_admin = self._is_admin(user)
            
            if is_admin:
                # 管理员可以看到所有消息
                if scope == 'individual':
                    # 个人消息：按 sent 参数过滤（否则显示所有个人消息）
                    if sent == 'true':
                        base_conditions &= Q(sender=user, scope='individual')
                    elif sent == 'false':
                        base_conditions &= Q(recipient=user, scope='individual')
                    else:
                        base_conditions &= Q(scope='individual')
                elif scope in ['all', 'students', 'teachers', 'admins']:
                    # 通知消息：根据范围过滤
                    notification_condition = Q(
                        recipient__isnull=True,
                        scope=scope
                    )
                    if sent == 'true':
                        personal_condition = Q(scope='individual', sender=user)
                    elif sent == 'false':
                        personal_condition = Q(scope='individual', recipient=user)
                    else:
                        personal_condition = Q(scope='individual')
                    base_conditions &= (personal_condition | notification_condition)
                else:
                    # 默认：管理员可查看所有消息；若传 sent，则按用户视角过滤
                    if sent == 'true':
                        base_conditions &= Q(sender=user)
                    elif sent == 'false':
                        base_conditions &= (Q(recipient=user) | Q(recipient__isnull=True, scope__in=self._get_user_scopes(user)))
                    else:
                        pass  # 不添加任何限制，返回所有消息
            else:
                # 教师只能看到与自己相关的个人消息和通知消息
                if scope == 'individual':
                    # 个人消息：只能看到发送给教师或教师发送的消息
                    if sent == 'true':
                        # 只查看已发送的消息
                        base_conditions &= Q(sender=user, scope='individual')
                    elif sent == 'false':
                        # 只查看已接收的消息
                        base_conditions &= Q(recipient=user, scope='individual')
                    else:
                        # 查看所有个人消息（发送和接收）
                        received_condition = Q(recipient=user, scope='individual')
                        sent_condition = Q(sender=user, scope='individual')
                        base_conditions &= (received_condition | sent_condition)
                elif scope in ['all', 'students', 'teachers', 'admins']:
                    # 通知消息：根据范围过滤
                    notification_condition = Q(recipient__isnull=True, scope=scope)
                    if sent == 'true':
                        base_conditions &= Q(sender=user)
                    elif sent == 'false':
                        base_conditions &= (Q(recipient=user, scope='individual') | notification_condition)
                    else:
                        personal_condition = Q(scope='individual') & (Q(recipient=user) | Q(sender=user))
                        base_conditions &= (personal_condition | notification_condition)
                else:
                    # 默认：获取教师相关的消息
                    user_scopes = self._get_user_scopes(user)
                    notification_condition = Q(recipient__isnull=True, scope__in=user_scopes)
                    if sent == 'true':
                        base_conditions &= Q(sender=user)
                    elif sent == 'false':
                        base_conditions &= (Q(recipient=user, scope='individual') | notification_condition)
                    else:
                        personal_condition = Q(scope='individual') & (Q(recipient=user) | Q(sender=user))
                        base_conditions &= (personal_condition | notification_condition)
        else:
            # 普通用户只能看到与自己相关的消息
            if scope == 'individual':
                if sent == 'true':
                    # 只查看已发送的消息
                    base_conditions &= Q(sender=user)
                elif sent == 'false':
                    # 只查看已接收的消息
                    base_conditions &= Q(recipient=user)
                else:
                    # 查看所有个人消息（发送和接收）
                    received_condition = Q(recipient=user)
                    sent_condition = Q(sender=user)
                    base_conditions &= (received_condition | sent_condition)
            elif scope in ['all', 'students', 'teachers', 'admins']:
                # 通知消息：根据范围过滤，包括个人消息和通知消息
                if sent == 'true':
                    # 已发送：只看自己发出的（包含通知）
                    personal_condition = Q(sender=user)
                elif sent == 'false':
                    # 已接收：只看收件箱个人消息
                    personal_condition = Q(recipient=user)
                else:
                    # 查看所有个人消息
                    personal_condition = Q(recipient=user) | Q(sender=user)
                
                notification_condition = Q(
                    recipient__isnull=True,
                    scope=scope
                )
                if sent == 'true':
                    base_conditions &= personal_condition
                else:
                    base_conditions &= (personal_condition | notification_condition)
            else:
                # 默认：获取用户相关的所有消息
                if sent == 'true':
                    # 已发送：只看自己发出的（包含通知）
                    base_conditions &= Q(sender=user)
                elif sent == 'false':
                    # 已接收：收件箱个人消息 + 可见通知
                    personal_condition = Q(recipient=user)
                    notification_condition = Q(
                        recipient__isnull=True,
                        scope__in=self._get_user_scopes(user)
                    )
                    base_conditions &= (personal_condition | notification_condition)
                else:
                    # 全部：个人消息 + 可见通知
                    personal_condition = Q(recipient=user) | Q(sender=user)
                    notification_condition = Q(
                        recipient__isnull=True,
                        scope__in=self._get_user_scopes(user)
                    )
                    base_conditions &= (personal_condition | notification_condition)
        
        # 可以根据消息类型过滤
        message_type = self.request.query_params.get('message_type')
        if message_type:
            base_conditions &= Q(message_type=message_type)
        
        # 可以排除特定消息类型
        exclude_message_type = self.request.query_params.get('exclude_message_type')
        if exclude_message_type:
            base_conditions &= ~Q(message_type=exclude_message_type)
        
        # 可以根据状态过滤
        status = self.request.query_params.get('status')
        if status:
            base_conditions &= Q(status=status)
        
        # 如果base_conditions为空（管理员和教师的默认情况），返回所有消息
        if not base_conditions:
            queryset = Message.objects.all()
        else:
            queryset = Message.objects.filter(base_conditions)
        
        # 对于普通用户，过滤掉已撤回的消息
        if not is_admin_or_teacher:
            queryset = queryset.exclude(status='recalled')
        
        return queryset.order_by('-created_at')
    
    def _is_admin_or_teacher(self, user):
        """检查用户是否为管理员或教师"""
        if user.is_superuser:
            return True
        
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        return any(role in ['管理员', '超级管理员', 'admin', '教师', 'teacher'] for role in role_names)
    
    def _is_admin(self, user):
        """检查用户是否为管理员"""
        if user.is_superuser:
            return True
        
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        return any(role in ['管理员', '超级管理员', 'admin'] for role in role_names)
    
    def perform_create(self, serializer):
        """创建消息时自动设置发送者"""
        user = self.request.user
        
        # 检查用户角色权限
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        # 验证个人消息必须有接收者（除非是系统消息如借用申请）
        scope = serializer.validated_data.get('scope')
        recipient = serializer.validated_data.get('recipient')
        message_type = serializer.validated_data.get('message_type')
        
        # 权限控制：学生只能发送个人消息
        if '学生' in role_names or 'student' in role_names:
            if scope != 'individual':
                from rest_framework import serializers
                raise serializers.ValidationError('学生只能发送个人消息')
            if not recipient:
                from rest_framework import serializers
                raise serializers.ValidationError('学生发送个人消息必须指定接收者')
        
        # 验证个人消息的接收者限制
        if scope == 'individual':
            if not recipient and message_type != 'borrow_request':
                from rest_framework import serializers
                raise serializers.ValidationError('个人消息必须指定接收者')
            
            # 个人消息只能有一个接收者
            if recipient:
                # 检查是否有多个接收者（通过email_recipients）
                email_recipients_str = serializer.validated_data.get('email_recipients', None)
                if email_recipients_str:
                    try:
                        import json
                        email_recipients = json.loads(email_recipients_str)
                        if email_recipients and len(email_recipients) > 1:
                            from rest_framework import serializers
                            raise serializers.ValidationError('个人消息只能发送给一个接收者')
                    except (json.JSONDecodeError, TypeError):
                        # 如果解析失败，忽略这个验证
                        pass
        
        # 验证范围消息的发送者权限
        if scope in ['students', 'teachers', 'admins', 'all']:
            # 只有教师和管理员可以发送范围消息
            if not ('教师' in role_names or 'teacher' in role_names or 
                   '管理员' in role_names or 'admin' in role_names or user.is_superuser):
                from rest_framework import serializers
                raise serializers.ValidationError('只有教师和管理员可以发送范围消息')
            
            # 范围消息不应该有具体的接收者
            if recipient:
                from rest_framework import serializers
                raise serializers.ValidationError('范围消息不能指定具体接收者')
        
        # 获取邮件发送选项
        send_email = serializer.validated_data.pop('send_email', False)
        email_recipients_str = serializer.validated_data.pop('email_recipients', None)
        
        # 解析email_recipients JSON字符串
        email_recipients = []
        if email_recipients_str:
            try:
                import json
                email_recipients = json.loads(email_recipients_str)
            except (json.JSONDecodeError, TypeError):
                email_recipients = []
        
        # 保存消息
        message = serializer.save(sender=self.request.user)
        message.send_email = send_email

        # 合理化 status 语义：
        # - 个人消息：unread/read/archived/recalled
        # - 通知类消息：draft/published/archived/recalled
        if message.scope == 'individual':
            # 借用流程消息/系统消息允许直接发布（用于展示），但已读仍由 MessageRead 决定
            if message.message_type in ['borrow_request', 'system_notice', 'announcement', 'maintenance']:
                message.status = 'published'
                message.published_at = message.published_at or timezone.now()
            else:
                message.status = 'unread'
        else:
            # 范围消息默认先发布（保持现有行为），如需草稿可扩展
            message.status = 'published'
            message.published_at = message.published_at or timezone.now()

        message.save(update_fields=['send_email', 'status', 'published_at'])

        # 发送者创建通知类消息时，默认对自己标记为已读，避免未读数与列表不一致
        if message.scope != 'individual':
            MessageRead.objects.get_or_create(message=message, user=message.sender, defaults={'read_at': timezone.now()})
        
        # 如果需要发送邮件
        if send_email:
            email_sent_success = False
            actual_email_recipients = []
            
            try:
                if email_recipients:
                    # 发送给指定收件人（email_recipients包含用户ID列表）
                    actual_email_recipients = self._get_email_addresses_from_user_ids(email_recipients)
                    if actual_email_recipients:
                        # 使用已注册的Celery异步任务逐个发送邮件
                        from .email_service import send_message_notification_async
                        task_results = []
                        for recipient_email in actual_email_recipients:
                            task_result = send_message_notification_async.delay(
                                recipient_email=recipient_email,
                                recipient_name=message.recipient.name if message.recipient else '用户',
                                sender_name=message.sender.name,
                                subject=message.subject,
                                content=message.content,
                                message_type=message.message_type
                            )
                            task_results.append(task_result)
                        logger.info(f"批量邮件发送任务已提交: 任务数量={len(task_results)}, 消息ID={message.message_id}")
                        email_sent_success = True
                else:
                    # 发送给所有相关用户
                    # 使用已注册的Celery异步任务发送邮件
                    from .email_service import send_message_notification_async
                    actual_email_recipients = self._get_email_addresses_for_message(message)
                    if actual_email_recipients:
                        task_results = []
                        for recipient_email in actual_email_recipients:
                            task_result = send_message_notification_async.delay(
                                recipient_email=recipient_email,
                                recipient_name='用户',
                                sender_name=message.sender.name,
                                subject=message.subject,
                                content=message.content,
                                message_type=message.message_type
                            )
                            task_results.append(task_result)
                        logger.info(f"批量邮件发送任务已提交: 任务数量={len(task_results)}, 消息ID={message.message_id}")
                        email_sent_success = True
                    else:
                        task_result = send_message_notification_async.delay(
                            recipient_email='admin@example.com',
                            recipient_name='用户',
                            sender_name=message.sender.name,
                            subject=message.subject,
                            content=message.content,
                            message_type=message.message_type
                        )
                        logger.info(f"消息邮件发送任务已提交: 任务ID={task_result.id}, 消息ID={message.message_id}")
                        email_sent_success = True
                
                # 更新邮件发送状态（标记为已提交到队列）
                if email_sent_success:
                    message.email_sent = True
                    message.email_sent_at = timezone.now()
                    if actual_email_recipients:
                        message.email_recipients = ','.join(actual_email_recipients)
                    message.save()
                    
            except Exception as e:
                logger.error(f"提交邮件发送任务失败: {e}")
                # 即使邮件发送失败，也保持send_email为True，但email_sent为False
        
        return message
    
    def create(self, request, *args, **kwargs):
        """重写create方法，根据send_email参数返回不同的响应"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = self.perform_create(serializer)
        
        # 如果请求了发送邮件，返回邮件发送状态
        send_email = request.data.get('send_email', False)
        if send_email:
            # 检查邮件发送状态
            email_sent = message.email_sent
            email_sent_at = message.email_sent_at
            
            return Response({
                'success': True,
                'message': '消息发送成功',
                'email_sent': email_sent,
                'email_sent_at': email_sent_at,
                'message_id': message.message_id,
                'subject': message.subject,
                'recipient': message.recipient.id if message.recipient else None,
                'recipient_name': message.recipient.name if message.recipient else None
            }, status=status.HTTP_201_CREATED)
        else:
            # 如果没有发送邮件，返回完整的消息对象
            serializer = self.get_serializer(message)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def _get_email_addresses_from_user_ids(self, user_ids):
        """从用户ID列表获取邮箱地址列表"""
        from .models import User, Student, Teacher
        
        email_addresses = []
        for user_id in user_ids:
            try:
                user = User.objects.get(id=user_id)
                # 优先使用用户的email字段
                if user.email:
                    email_addresses.append(user.email)
                else:
                    # 如果没有email，尝试从student或teacher表获取
                    if hasattr(user, 'student') and user.student and user.student.email:
                        email_addresses.append(user.student.email)
                    elif hasattr(user, 'teacher') and user.teacher and user.teacher.email:
                        email_addresses.append(user.teacher.email)
            except User.DoesNotExist:
                continue
        return email_addresses
    
    def _get_email_addresses_for_message(self, message):
        """根据消息类型获取收件人邮箱地址列表"""
        from .models import User, Student, Teacher
        
        email_addresses = []
        
        if message.scope == 'individual' and message.recipient:
            # 个人消息：发送给指定接收者
            try:
                user = User.objects.get(id=message.recipient.id)
                if user.email:
                    email_addresses.append(user.email)
                else:
                    # 尝试从student或teacher表获取
                    if hasattr(user, 'student') and user.student and user.student.email:
                        email_addresses.append(user.student.email)
                    elif hasattr(user, 'teacher') and user.teacher and user.teacher.email:
                        email_addresses.append(user.teacher.email)
            except User.DoesNotExist:
                pass
        else:
            # 全站消息：发送给所有相关用户
            if message.scope == 'students':
                students = Student.objects.filter(email__isnull=False).exclude(email='')
                email_addresses.extend([student.email for student in students])
            elif message.scope == 'teachers':
                teachers = Teacher.objects.filter(email__isnull=False).exclude(email='')
                email_addresses.extend([teacher.email for teacher in teachers])
            elif message.scope == 'admins':
                admins = User.objects.filter(is_superuser=True, email__isnull=False).exclude(email='')
                email_addresses.extend([admin.email for admin in admins])
            elif message.scope == 'all':
                # 发送给所有有邮箱的用户
                all_users = User.objects.filter(email__isnull=False).exclude(email='')
                email_addresses.extend([user.email for user in all_users])
        
        return email_addresses
    
    def _get_user_scopes(self, user):
        """根据用户角色获取可查看的消息范围"""
        scopes = ['all']  # 所有用户都可以看到全站消息
        
        # 检查用户角色 - 通过UserRole模型获取
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        if '学生' in role_names or 'student' in role_names:
            scopes.append('students')
        elif '教师' in role_names or 'teacher' in role_names:
            scopes.append('teachers')
        elif user.is_superuser or '管理员' in role_names or 'admin' in role_names:
            scopes.append('admins')
        
        return scopes

    def _expected_audience_count(self, message):
        """
        群发/范围通知：估算应送达人数（与业务可见范围一致，仅作统计参考）。
        个人消息或带明确收件人时返回 None。
        """
        from .models import User, Student, Teacher

        if message.scope == 'individual' or message.recipient_id is not None:
            return None

        if message.scope == 'students':
            return Student.objects.count()
        if message.scope == 'teachers':
            return Teacher.objects.count()
        if message.scope == 'admins':
            admin_ids = UserRole.objects.filter(
                role__name__in=['管理员', '超级管理员', 'admin']
            ).values_list('user_id', flat=True)
            return User.objects.filter(
                Q(pk__in=admin_ids) | Q(is_superuser=True)
            ).distinct().count()
        if message.scope == 'all':
            return User.objects.filter(is_active=True).count()
        return None

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """获取未读消息数量（个人消息 + 可见通知消息）"""
        user = request.user

        inbox_unread = Message.objects.filter(
            recipient=user,
            scope='individual',
            status='unread'
        ).exclude(status__in=['recalled', 'archived']).count()

        notification_qs = Message.objects.filter(
            recipient__isnull=True,
            message_type__in=['system_notice', 'reminder', 'announcement', 'maintenance']
        ).exclude(status__in=['recalled', 'archived'])
        notification_qs = notification_qs.filter(scope__in=self._get_user_scopes(user))

        # 自己发布的通知不计入未读
        notification_qs = notification_qs.exclude(sender=user)

        read_ids = MessageRead.objects.filter(user=user, message__in=notification_qs).values_list('message_id', flat=True)
        notice_unread = notification_qs.exclude(message_id__in=read_ids).count()

        return Response({'unread_count': int(inbox_unread) + int(notice_unread)})

    @action(detail=False, methods=['get'])
    def feed(self, request):
        """消息流：默认近一周 + 未读置顶且永远包含 + 支持周/月/全部与分页"""
        user = request.user
        now = timezone.now()

        period = (request.query_params.get('period') or 'week').lower()
        include_unread = str(request.query_params.get('include_unread', 'true')).lower() not in ['0', 'false', 'no']
        search = (request.query_params.get('search') or '').strip()
        read_status = (request.query_params.get('read_status') or '').strip().lower()

        # 可选：自定义时间区间（优先级高于 period）
        start_str = request.query_params.get('start')
        end_str = request.query_params.get('end')

        start_dt = None
        end_dt = None
        if start_str:
            try:
                start_dt = datetime.fromisoformat(str(start_str).replace('Z', '+00:00'))
                if timezone.is_naive(start_dt):
                    start_dt = timezone.make_aware(start_dt)
            except Exception:
                return Response({'error': 'start 格式错误'}, status=status.HTTP_400_BAD_REQUEST)
        if end_str:
            try:
                end_dt = datetime.fromisoformat(str(end_str).replace('Z', '+00:00'))
                if timezone.is_naive(end_dt):
                    end_dt = timezone.make_aware(end_dt)
            except Exception:
                return Response({'error': 'end 格式错误'}, status=status.HTTP_400_BAD_REQUEST)

        if start_dt and end_dt and end_dt <= start_dt:
            return Response({'error': 'end 必须晚于 start'}, status=status.HTTP_400_BAD_REQUEST)

        if not start_dt and not end_dt:
            if period == 'week':
                start_dt = now - timezone.timedelta(days=7)
                end_dt = now
            elif period == 'month':
                start_dt = now - timezone.timedelta(days=30)
                end_dt = now
            elif period == 'all':
                start_dt = None
                end_dt = None
            else:
                return Response({'error': 'period 仅支持 week/month/all'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # 仅给出 start 时，默认 end=now；仅给出 end 时，默认 start=None
            if start_dt and not end_dt:
                end_dt = now

        base_qs = self.get_queryset().exclude(status__in=['recalled', 'archived'])

        # 搜索（主题或内容）
        if search:
            base_qs = base_qs.filter(Q(subject__icontains=search) | Q(content__icontains=search))

        # 与 MessageSerializer.get_is_read 对齐：个人信对发送方/旁观方只看 status，对收件方才合并 MessageRead
        read_exists = MessageRead.objects.filter(user=user, message=OuterRef('pk'))
        base_qs = base_qs.annotate(
            is_read_db=Case(
                When(
                    Q(scope='individual', sender_id=user.id),
                    then=Case(
                        When(status='read', then=Value(True)),
                        default=Value(False),
                        output_field=BooleanField(),
                    ),
                ),
                When(
                    Q(scope='individual', recipient_id=user.id),
                    then=Case(
                        When(status='read', then=Value(True)),
                        default=Exists(read_exists),
                        output_field=BooleanField(),
                    ),
                ),
                When(
                    Q(scope='individual'),
                    then=Case(
                        When(status='read', then=Value(True)),
                        default=Value(False),
                        output_field=BooleanField(),
                    ),
                ),
                default=Exists(read_exists),
                output_field=BooleanField(),
            )
        )

        # 已读/未读筛选（基于 MessageRead）
        if read_status in ['unread', 'read']:
            base_qs = base_qs.filter(is_read_db=(read_status == 'read'))

        # 时间过滤：读消息受时间窗口限制；未读永远包含
        if start_dt and end_dt:
            if include_unread:
                base_qs = base_qs.filter(Q(is_read_db=False) | Q(created_at__gte=start_dt, created_at__lte=end_dt))
            else:
                base_qs = base_qs.filter(created_at__gte=start_dt, created_at__lte=end_dt)

        base_qs = base_qs.order_by('is_read_db', '-created_at')

        page = self.paginate_queryset(base_qs)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(base_qs, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """标记消息为已读"""
        try:
            message = self.get_object()
            user = request.user
            
            # 检查用户是否有权限标记此消息为已读
            # 必须先排除发送者：否则「管理员且为发送者」会误走管理员分支，产生 MessageRead，导致列表里显示已读
            can_mark_read = False
            if message.sender_id == user.id:
                can_mark_read = False
            elif message.recipient_id == user.id:
                can_mark_read = True
            elif message.scope != 'individual' and message.recipient is None:
                # 范围通知：在可见 scope 内的用户可标记
                user_scopes = self._get_user_scopes(user)
                if message.scope in user_scopes:
                    can_mark_read = True
            elif user.is_superuser or self._is_admin_or_teacher(user):
                # 仅允许对群发/范围通知标记已读（测试或代读）；他人私信不允许，避免无意义 MessageRead
                if message.scope != 'individual':
                    can_mark_read = True

            if not can_mark_read:
                return Response({'message': '没有权限标记此消息为已读'}, status=status.HTTP_400_BAD_REQUEST)
            
            # 使用模型方法标记消息为已读
            message.mark_as_read_by_user(user)
            
            return Response({'message': '消息已标记为已读'})
        except Exception as e:
            return Response({'error': f'标记消息为已读失败: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['get'])
    def read_receipts(self, request, pk=None):
        """
        查看群发/范围通知的每人已读明细（基于 MessageRead）。
        权限：发送者、超级管理员、教师或管理员。
        """
        message = self.get_object()
        user = request.user

        if message.scope == 'individual' or message.recipient_id is not None:
            return Response(
                {'detail': '仅群发型/范围通知支持查看阅读明细'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not (
            message.sender_id == user.id
            or user.is_superuser
            or self._is_admin_or_teacher(user)
        ):
            return Response({'detail': '无权查看阅读明细'}, status=status.HTTP_403_FORBIDDEN)

        try:
            limit_raw = request.query_params.get('limit', '500')
            limit_n = min(max(int(limit_raw), 1), 2000)
        except ValueError:
            limit_n = 500

        read_total = MessageRead.objects.filter(message=message).count()
        reads_qs = (
            MessageRead.objects.filter(message=message)
            .select_related('user')
            .order_by('-read_at')[:limit_n]
        )
        reads = [
            {
                'user_id': r.user_id,
                'user_name': r.user.name if r.user else '',
                'read_at': r.read_at,
            }
            for r in reads_qs
        ]

        audience_expected = self._expected_audience_count(message)
        payload = {
            'message_id': message.message_id,
            'scope': message.scope,
            'audience_expected': audience_expected,
            'read_count': read_total,
            'reads_truncated': read_total > len(reads),
            'reads': reads,
        }
        if audience_expected is not None:
            payload['unread_estimate'] = max(0, audience_expected - read_total)
        return Response(payload)

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        """归档消息"""
        message = self.get_object()
        message.status = 'archived'
        message.save()
        return Response({'message': '消息已归档'})
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """标记所有消息为已读"""
        try:
            user = request.user

            # 只标记当前用户“有权限标记为已读”的消息
            to_mark = []

            # 收件箱个人消息
            inbox_qs = Message.objects.filter(
                recipient=user,
                scope='individual'
            ).exclude(status__in=['recalled', 'archived'])
            to_mark.extend(list(inbox_qs))

            # 通知类（范围消息）：仅标记用户可见范围
            notice_qs = Message.objects.filter(
                recipient__isnull=True
            ).exclude(status__in=['recalled', 'archived'])

            user_scopes = self._get_user_scopes(user)
            notice_qs = notice_qs.filter(scope__in=user_scopes)
            to_mark.extend(list(notice_qs))

            if not to_mark:
                return Response({'message': '没有可标记为已读的消息'})

            read_records = [
                MessageRead(message=m, user=user, read_at=timezone.now())
                for m in to_mark
            ]
            MessageRead.objects.bulk_create(read_records, ignore_conflicts=True)

            # 仅对“收件箱个人消息”同步 status=read（保持通知类 status 语义）
            updated_count = Message.objects.filter(
                message_id__in=[m.message_id for m in to_mark],
                scope='individual',
                recipient=user
            ).update(status='read')

            return Response({'message': f'所有消息已标记为已读，共更新{updated_count}条消息'})
        except Exception as e:
            return Response({'error': f'批量标记为已读失败: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """发布消息（用于通知类消息）"""
        message = self.get_object()
        if message.message_type in ['system_notice', 'announcement', 'maintenance']:
            message.status = 'published'
            message.published_at = timezone.now()
            message.save()
            return Response({'message': '消息已发布'})
        return Response({'error': '只有通知类消息可以发布'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def recall(self, request, pk=None):
        """撤回消息"""
        message = self.get_object()
        
        # 检查权限：只有发送者可以撤回消息
        if message.sender != request.user:
            return Response({'error': '只有发送者可以撤回消息'}, status=status.HTTP_403_FORBIDDEN)
        
        # 检查消息状态：草稿/已发布/未读/已读可撤回
        if message.status in ['archived', 'recalled']:
            return Response({'error': '该消息无法撤回'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查时间限制：发送时间不超过24小时
        from datetime import timedelta
        if message.created_at < timezone.now() - timedelta(hours=24):
            return Response({'error': '消息发送超过24小时，无法撤回'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 更新消息状态为已撤回
        message.status = 'recalled'
        message.save()
        
        serializer = MessageSerializer(message)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def send_email(self, request, pk=None):
        """发送邮件通知"""
        message = self.get_object()
        
        # 检查权限：只有管理员和教师可以发送邮件
        if not self._is_admin_or_teacher(request.user):
            return Response({'error': '没有权限发送邮件'}, status=status.HTTP_403_FORBIDDEN)
        
        # 检查消息状态
        if message.status != 'published':
            return Response({'error': '只能发送已发布的消息'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 检查是否已经发送过邮件
        if message.email_sent:
            return Response({'error': '邮件已经发送过'}, status=status.HTTP_400_BAD_REQUEST)
        
        # 发送邮件
        from .notification_utils import send_message_email_notification
        success = send_message_email_notification(message)
        
        if success:
            return Response({'message': '邮件发送成功'})
        else:
            return Response({'error': '邮件发送失败'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=False, methods=['get'])
    def email_recipients(self, request):
        """获取邮件收件人列表（用于老师选择邮件收件人）"""
        # 检查权限：只有管理员和教师可以获取收件人列表
        if not self._is_admin_or_teacher(request.user):
            return Response({'error': '没有权限获取收件人列表'}, status=status.HTTP_403_FORBIDDEN)
        
        from .models import User, Student, Teacher
        
        # 获取所有用户的基本信息
        users = User.objects.all().values('user_id', 'name', 'email')
        students = Student.objects.all().values('student_id', 'name', 'college__name')
        teachers = Teacher.objects.all().values('teacher_id', 'name', 'email', 'college__name')
        
        # 构建收件人列表
        recipients = []
        
        # 添加学生
        for student in students:
            try:
                user = User.objects.get(user_id=student['student_id'])
                recipients.append({
                    'type': 'student',
                    'id': student['student_id'],
                    'name': student['name'],
                    'email': user.email,
                    'college': student['college__name'] or '未分配',
                    'display_name': f"{student['name']} ({student['student_id']}) - {student['college__name'] or '未分配'}"
                })
            except User.DoesNotExist:
                continue
        
        # 添加教师
        for teacher in teachers:
            recipients.append({
                'type': 'teacher',
                'id': teacher['teacher_id'],
                'name': teacher['name'],
                'email': teacher['email'],
                'college': teacher['college__name'] or '未分配',
                'display_name': f"{teacher['name']} ({teacher['teacher_id']}) - {teacher['college__name'] or '未分配'}"
            })
        
        # 按姓名排序
        recipients.sort(key=lambda x: x['name'])
        
        return Response({
            'success': True,
            'data': recipients,
            'total': len(recipients)
        })
    
    def destroy(self, request, *args, **kwargs):
        """删除消息 - 只有管理员可以删除消息"""
        message = self.get_object()
        user = request.user
        
        # 检查用户是否有权限删除此消息
        can_delete = False
        
        # 检查用户角色权限
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        role_names = [user_role.role.name for user_role in user_roles]
        
        # 管理员可以删除任何消息
        if user.is_superuser or self._is_admin_or_teacher(user):
            can_delete = True
        elif '学生' in role_names or 'student' in role_names:
            # 学生不能删除任何消息（包括自己发送的）
            can_delete = False
        elif message.sender == user:
            # 非学生用户（教师等）可以删除自己发送的消息
            can_delete = True
        
        if not can_delete:
            return Response({'message': '没有权限删除此消息'}, status=status.HTTP_403_FORBIDDEN)
        
        # 删除消息
        message.delete()
        return Response({'message': '消息已删除'}, status=status.HTTP_204_NO_CONTENT)


class NotificationViewSet(viewsets.ModelViewSet):
    """通知管理视图集（基于 Message 模型，适配前端 /notifications/*）"""

    queryset = Message.objects.all()
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated, IsNotBanned]

    def get_queryset(self):
        user = self.request.user

        qs = Message.objects.filter(
            recipient__isnull=True,
            message_type__in=['system_notice', 'reminder', 'announcement', 'maintenance']
        ).exclude(status='recalled')

        # 只返回用户可见范围内的通知
        user_scopes = MessageViewSet._get_user_scopes(self, user)
        qs = qs.filter(scope__in=user_scopes)

        notification_type = self.request.query_params.get('notification_type')
        if notification_type:
            mapping = {
                'system': 'system_notice',
                'reminder': 'reminder',
                'announcement': 'announcement',
                'maintenance': 'maintenance'
            }
            qs = qs.filter(message_type=mapping.get(notification_type, notification_type))

        scope = self.request.query_params.get('scope')
        if scope:
            qs = qs.filter(scope=scope)

        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(Q(subject__icontains=search) | Q(content__icontains=search))

        return qs.order_by('-created_at')

    def perform_create(self, serializer):
        message = serializer.save(sender=self.request.user)
        # 通知默认发布
        if not message.status:
            message.status = 'published'
        if not message.published_at:
            message.published_at = timezone.now()
        message.save(update_fields=['status', 'published_at'])

    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        user = request.user
        qs = self.get_queryset().exclude(status__in=['archived']).exclude(sender=user)
        read_ids = MessageRead.objects.filter(
            user=user,
            message__in=qs
        ).values_list('message_id', flat=True)
        return Response({'unread_count': qs.exclude(message_id__in=read_ids).count()})

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        message = self.get_object()
        MessageRead.objects.get_or_create(
            message=message,
            user=request.user,
            defaults={'read_at': timezone.now()}
        )
        return Response({'message': '通知已标记为已读'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        user = request.user
        qs = self.get_queryset().exclude(status__in=['archived'])
        to_mark = list(qs)
        if not to_mark:
            return Response({'message': '没有可标记为已读的通知'})

        records = [MessageRead(message=m, user=user, read_at=timezone.now()) for m in to_mark]
        MessageRead.objects.bulk_create(records, ignore_conflicts=True)
        return Response({'message': '所有通知已标记为已读'})

    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        notification = self.get_object()
        if not (request.user.is_superuser or MessageViewSet._is_admin_or_teacher(self, request.user)):
            return Response({'error': '没有权限发布通知'}, status=status.HTTP_403_FORBIDDEN)

        notification.status = 'published'
        notification.published_at = timezone.now()
        notification.save(update_fields=['status', 'published_at'])
        return Response({'message': '通知已发布'})

    @action(detail=True, methods=['post'])
    def archive(self, request, pk=None):
        notification = self.get_object()
        if not (request.user.is_superuser or MessageViewSet._is_admin_or_teacher(self, request.user)):
            return Response({'error': '没有权限归档通知'}, status=status.HTTP_403_FORBIDDEN)

        notification.status = 'archived'
        notification.save(update_fields=['status'])
        return Response({'message': '通知已归档'})

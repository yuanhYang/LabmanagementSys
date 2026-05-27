from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import (
    User, Role, Permission, UserRole, RolePermission,
    Student, Teacher, Device, Lab, BorrowRecord, MaintenanceRecord, LoginRecord,
    College, TeacherLabAssociation, BorrowRequest, BorrowExtensionRequest, Message, MessageRead
)


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True)
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'user_id', 'username', 'name', 'email', 'domain_id',
            'password', 'password_confirm', 'is_active', 'is_staff', 'is_superuser',
            'status', 'status_reason', 'status_changed_at', 'college',
            'roles', 'permissions', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_roles(self, obj):
        """获取用户角色"""
        try:
            from .utils import PermissionManager
            roles = PermissionManager.get_user_roles(obj)
            return [{'role_id': role.role_id, 'name': role.name, 'description': role.description} for role in roles]
        except Exception as e:
            # 如果获取角色失败，返回空列表
            return []
    
    def get_permissions(self, obj):
        """获取用户权限"""
        try:
            from .utils import PermissionManager
            permissions = PermissionManager.get_user_permissions(obj)
            return [{'perm_id': perm.perm_id, 'resource': perm.resource, 'action': perm.action, 'description': perm.description} for perm in permissions]
        except Exception as e:
            # 如果获取权限失败，返回空列表
            return []
    
    def validate(self, attrs):
        # 只有在提供密码时才验证密码确认
        if 'password' in attrs and 'password_confirm' in attrs:
            if attrs['password'] != attrs['password_confirm']:
                raise serializers.ValidationError("密码确认不匹配")
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

class UserLoginSerializer(serializers.Serializer):
    """用户登录序列化器"""
    username = serializers.CharField()
    password = serializers.CharField()
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('用户名或密码错误')
            
            # 检查用户是否被完全禁止登录（banned状态）
            from .models import Student, Teacher
            try:
                student = Student.objects.get(student_id=user.user_id)
                if student.status == 'banned':
                    raise serializers.ValidationError('您的账户已被禁止登录，请联系管理员')
            except Student.DoesNotExist:
                pass
            
            try:
                teacher = Teacher.objects.get(teacher_id=user.user_id)
                if teacher.status == 'banned':
                    raise serializers.ValidationError('您的账户已被禁止登录，请联系管理员')
            except Teacher.DoesNotExist:
                pass
            
            # 检查用户是否被禁用（is_active=False）
            if not user.is_active:
                raise serializers.ValidationError('您的账户已被禁用，请联系管理员')
            
            attrs['user'] = user
        else:
            raise serializers.ValidationError('必须提供用户名和密码')
        
        return attrs


class RoleSerializer(serializers.ModelSerializer):
    """角色序列化器"""
    parent_role_name = serializers.CharField(source='parent_role.name', read_only=True)
    
    class Meta:
        model = Role
        fields = [
            'role_id', 'name', 'domain_id', 'parent_role', 'parent_role_name',
            'description', 'created_at', 'updated_at'
        ]
        read_only_fields = ['role_id', 'created_at', 'updated_at']


class PermissionSerializer(serializers.ModelSerializer):
    """权限序列化器"""
    class Meta:
        model = Permission
        fields = ['perm_id', 'resource', 'action', 'description', 'created_at']
        read_only_fields = ['perm_id', 'created_at']


class UserRoleSerializer(serializers.ModelSerializer):
    """用户角色关联序列化器"""
    user_name = serializers.CharField(source='user.name', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    
    class Meta:
        model = UserRole
        fields = ['id', 'user', 'role', 'user_name', 'role_name', 'assigned_at']
        read_only_fields = ['id', 'assigned_at']


class RolePermissionSerializer(serializers.ModelSerializer):
    """角色权限关联序列化器"""
    role_name = serializers.CharField(source='role.name', read_only=True)
    permission_name = serializers.CharField(source='permission', read_only=True)
    
    class Meta:
        model = RolePermission
        fields = ['id', 'role', 'permission', 'role_name', 'permission_name', 'assigned_at']
        read_only_fields = ['id', 'assigned_at']


class LabSerializer(serializers.ModelSerializer):
    """实验室序列化器"""
    device_count = serializers.SerializerMethodField()
    available_devices = serializers.SerializerMethodField()
    borrowed_devices = serializers.SerializerMethodField()
    maintenance_devices = serializers.SerializerMethodField()
    college_name = serializers.SerializerMethodField()
    principal_teacher_id = serializers.SerializerMethodField()
    principal_teacher_no = serializers.SerializerMethodField()
    
    class Meta:
        model = Lab
        fields = [
            'lab_id', 'name', 'location', 'principal', 'description', 'college', 'college_name',
            'principal_teacher_id', 'principal_teacher_no',
            'device_count', 'available_devices', 'borrowed_devices', 'maintenance_devices',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['lab_id', 'created_at', 'updated_at']
    
    def get_device_count(self, obj):
        return obj.device_set.count()
    
    def get_available_devices(self, obj):
        return obj.device_set.filter(status='available').count()
    
    def get_borrowed_devices(self, obj):
        return obj.device_set.filter(status='borrowed').count()
    
    def get_maintenance_devices(self, obj):
        return obj.device_set.filter(status='maintenance').count()
    
    def get_college_name(self, obj):
        return obj.college.name if obj.college else '未分配'

    def get_principal_teacher_id(self, obj):
        try:
            teacher = Teacher.objects.filter(lab=obj, name=obj.principal).first()
            return teacher.id if teacher else None
        except Exception:
            return None

    def get_principal_teacher_no(self, obj):
        try:
            teacher = Teacher.objects.filter(lab=obj, name=obj.principal).first()
            return teacher.teacher_id if teacher else None
        except Exception:
            return None


class StudentSerializer(serializers.ModelSerializer):
    """学生序列化器"""
    borrow_count = serializers.SerializerMethodField()
    current_borrows = serializers.SerializerMethodField()
    total_borrows = serializers.SerializerMethodField()
    overdue_count = serializers.SerializerMethodField()
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    college_name = serializers.SerializerMethodField()
    
    # User相关字段
    user_id = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField(method_name='get_email')  # 只读的email字段，从User表获取
    is_active = serializers.SerializerMethodField()
    last_login = serializers.SerializerMethodField()
    user_status = serializers.SerializerMethodField()
    user_status_reason = serializers.SerializerMethodField()
    user_status_changed_at = serializers.SerializerMethodField()
    
    
    class Meta:
        model = Student
        fields = [
            'id', 'student_id', 'name', 'gender', 'gender_display', 'birth_date', 'class_no',
            'telephone', 'in_date', 'address', 'college', 'college_name', 'status', 'status_reason', 'status_changed_at',
            'borrow_count', 'total_borrows', 'current_borrows', 'overdue_count', 
            'user_id', 'username', 'email', 'is_active', 'last_login', 'user_status', 'user_status_reason', 'user_status_changed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_borrow_count(self, obj):
        return obj.borrowrecord_set.count()
    
    def get_total_borrows(self, obj):
        return obj.borrowrecord_set.count()
    
    def get_current_borrows(self, obj):
        current_borrows = obj.borrowrecord_set.filter(status='borrowed')
        return BorrowRecordSerializer(current_borrows, many=True).data
    
    def get_overdue_count(self, obj):
        """获取逾期次数统计（从was_overdue字段统计）"""
        return obj.borrowrecord_set.filter(was_overdue=True).count()
    
    def get_college_name(self, obj):
        return obj.college.name if obj.college else '未分配'
    
    def get_user_id(self, obj):
        """获取用户ID"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.user_id
        except User.DoesNotExist:
            return obj.student_id
    
    def get_username(self, obj):
        """获取用户名"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.username
        except User.DoesNotExist:
            return obj.student_id
    
    def get_email(self, obj):
        """获取邮箱显示值"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.email
        except User.DoesNotExist:
            return None
    
    def get_is_active(self, obj):
        """获取用户激活状态"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.is_active
        except User.DoesNotExist:
            return True
    
    def get_last_login(self, obj):
        """获取最后登录时间"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.last_login
        except User.DoesNotExist:
            return None
    
    def get_user_status(self, obj):
        """获取用户状态"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.status
        except User.DoesNotExist:
            return 'normal'
    
    def get_user_status_reason(self, obj):
        """获取用户状态变更原因"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.status_reason
        except User.DoesNotExist:
            return None
    
    def get_user_status_changed_at(self, obj):
        """获取用户状态变更时间"""
        try:
            user = User.objects.get(user_id=obj.student_id)
            return user.status_changed_at
        except User.DoesNotExist:
            return None
    
    def update(self, instance, validated_data):
        """重写update方法以处理email字段"""
        # 对于write_only字段，需要从initial_data中获取
        email = None
        if hasattr(self, 'initial_data') and 'email' in self.initial_data:
            email = self.initial_data['email']
        
        # 更新学生信息
        student = super().update(instance, validated_data)
        
        # 如果提供了email，更新对应的User记录
        if email is not None:
            try:
                user = User.objects.get(user_id=student.student_id)
                user.email = email
                user.save()
            except User.DoesNotExist:
                # 如果User不存在，创建新的User记录
                user = User.objects.create(
                    user_id=student.student_id,
                    username=student.student_id,
                    name=student.name,
                    email=email,
                    is_active=True
                )
        
        return student


class TeacherSerializer(serializers.ModelSerializer):
    """教师序列化器"""
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    approved_borrows = serializers.SerializerMethodField()
    pending_borrows = serializers.SerializerMethodField()
    active_days = serializers.SerializerMethodField()
    processing_efficiency = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()
    is_admin = serializers.SerializerMethodField()
    user_id = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()
    last_login = serializers.SerializerMethodField()
    college_name = serializers.SerializerMethodField()
    lab_name = serializers.SerializerMethodField()
    
    # 支持多种日期格式
    birth_date = serializers.DateField(input_formats=['%Y-%m-%d', '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ'])
    hire_date = serializers.DateField(input_formats=['%Y-%m-%d', '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ'])
    
    class Meta:
        model = Teacher
        fields = [
            'id', 'teacher_id', 'user_id', 'username', 'name', 'gender', 'gender_display', 'birth_date',
            'position', 'telephone', 'email', 'hire_date', 'address', 'college', 'college_name',
            'lab', 'lab_name', 'status', 'status_reason', 'status_changed_at', 'is_active', 'is_admin', 'last_login',
            'approved_borrows', 'pending_borrows', 'active_days', 'processing_efficiency', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_approved_borrows(self, obj):
        """获取已批准的借用记录数量"""
        from .models import BorrowRequest
        return BorrowRequest.objects.filter(
            teacher=obj,
            status='approved'
        ).count()
    
    def get_pending_borrows(self, obj):
        """获取待处理的借用记录数量"""
        from .models import BorrowRequest
        return BorrowRequest.objects.filter(
            teacher=obj,
            status='pending'
        ).count()
    
    def get_active_days(self, obj):
        """获取活跃天数（最近30天有处理记录的日期数）"""
        from .models import BorrowRequest
        from django.utils import timezone
        from datetime import timedelta
        
        thirty_days_ago = timezone.now() - timedelta(days=30)
        active_dates = BorrowRequest.objects.filter(
            teacher=obj,
            response_date__gte=thirty_days_ago
        ).values_list('response_date__date', flat=True).distinct()
        
        return len(set(active_dates))
    
    def get_processing_efficiency(self, obj):
        """获取处理效率（平均处理时间，单位：小时）"""
        from .models import BorrowRequest
        from django.db.models import Avg, F
        from django.utils import timezone
        
        # 计算已处理申请的平均处理时间
        processed_requests = BorrowRequest.objects.filter(
            teacher=obj,
            status__in=['approved', 'rejected'],
            response_date__isnull=False
        )
        
        if not processed_requests.exists():
            return 0
        
        # 手动计算平均处理时间（避免使用Extract函数）
        total_hours = 0
        count = 0
        
        for request in processed_requests:
            if request.request_date and request.response_date:
                # 计算时间差（秒）
                time_diff_seconds = (request.response_date - request.request_date).total_seconds()
                # 转换为小时
                hours = time_diff_seconds / 3600
                total_hours += hours
                count += 1
        
        if count == 0:
            return 0
        
        avg_hours = total_hours / count
        return round(avg_hours, 2)
    
    def get_is_active(self, obj):
        """获取用户激活状态"""
        try:
            from .models import User
            # 尝试多种方式查找对应的User
            user = None
            try:
                user = User.objects.get(user_id=obj.teacher_id)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(name=obj.name)
                except User.DoesNotExist:
                    try:
                        user = User.objects.get(email=obj.email)
                    except User.DoesNotExist:
                        pass
            return user.is_active if user else True  # 默认返回True（正常状态）
        except:
            return True  # 默认返回True（正常状态）

    def get_is_admin(self, obj):
        try:
            from .models import User, UserRole
            user = None
            try:
                user = User.objects.get(user_id=obj.teacher_id)
            except User.DoesNotExist:
                return False

            return UserRole.objects.filter(
                user=user,
                role__name__in=['管理员', '超级管理员', 'admin']
            ).exists()
        except Exception:
            return False
    
    def get_user_id(self, obj):
        """获取用户ID"""
        try:
            from .models import User
            user = None
            try:
                user = User.objects.get(user_id=obj.teacher_id)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(name=obj.name)
                except User.DoesNotExist:
                    try:
                        user = User.objects.get(email=obj.email)
                    except User.DoesNotExist:
                        pass
            return user.user_id if user else obj.teacher_id
        except:
            return obj.teacher_id
    
    def get_username(self, obj):
        """获取用户名"""
        try:
            from .models import User
            user = None
            try:
                user = User.objects.get(user_id=obj.teacher_id)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(name=obj.name)
                except User.DoesNotExist:
                    try:
                        user = User.objects.get(email=obj.email)
                    except User.DoesNotExist:
                        pass
            return user.username if user else obj.teacher_id
        except:
            return obj.teacher_id
    
    def get_last_login(self, obj):
        """获取最后登录时间"""
        try:
            from .models import User
            user = None
            try:
                user = User.objects.get(user_id=obj.teacher_id)
            except User.DoesNotExist:
                try:
                    user = User.objects.get(name=obj.name)
                except User.DoesNotExist:
                    try:
                        user = User.objects.get(email=obj.email)
                    except User.DoesNotExist:
                        pass
            return user.last_login if user else None
        except:
            return None
    
    def get_college_name(self, obj):
        return obj.college.name if obj.college else '未分配'
    
    def get_lab_name(self, obj):
        return obj.lab.name if obj.lab else '未分配'
    
    def validate_birth_date(self, value):
        """验证出生日期格式"""
        if isinstance(value, str):
            # 处理ISO格式的日期时间字符串
            if 'T' in value:
                value = value.split('T')[0]
        return value
    
    def create(self, validated_data):
        """创建教师时自动创建用户账户"""
        from .models import User, UserRole, Role
        from .auth_utils import build_default_password
        
        # 创建教师记录
        teacher = Teacher.objects.create(**validated_data)
        
        # 自动创建用户账户
        try:
            user, user_created = User.objects.get_or_create(
                user_id=teacher.teacher_id,
                defaults={
                    'username': teacher.teacher_id,
                    'name': teacher.name,
                    'email': teacher.email,
                    'is_active': True,
                }
            )
            if user_created or not user.has_usable_password():
                user.set_password(build_default_password(teacher.teacher_id))
                user.save()
            
            # 自动分配教师角色
            teacher_role, created = Role.objects.get_or_create(
                name='教师',
                defaults={'description': '教师用户角色'}
            )
            
            UserRole.objects.get_or_create(
                user=user,
                role=teacher_role
            )
            
        except Exception as e:
            # 用户创建失败不影响教师创建
            print(f"创建教师用户账户失败: {e}")
        
        return teacher


class DeviceSerializer(serializers.ModelSerializer):
    """设备序列化器"""
    lab_name = serializers.CharField(source='lab.name', read_only=True)
    lab_location = serializers.CharField(source='lab.location', read_only=True)
    borrow_count = serializers.SerializerMethodField()
    current_borrower_info = serializers.SerializerMethodField()
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    maintenance_count = serializers.SerializerMethodField()
    last_maintenance = serializers.SerializerMethodField()
    purchase_date = serializers.DateField(input_formats=['%Y-%m-%d', '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ'])
    current_borrow_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S'], required=False, allow_null=True)
    current_expected_return_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S'], required=False, allow_null=True)
    
    class Meta:
        model = Device
        fields = [
            'device_id', 'name', 'model', 'purchase_date', 'status', 'status_display',
            'lab', 'lab_name', 'lab_location', 'current_borrower', 'current_borrow_date',
            'current_expected_return_date', 'description', 'can_remote_process', 'required_position_level',
            'borrow_count', 'current_borrower_info', 'maintenance_count', 'last_maintenance', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['device_id', 'created_at', 'updated_at']
    
    def get_borrow_count(self, obj):
        return obj.borrowrecord_set.count()
    
    def get_current_borrower_info(self, obj):
        """获取当前借用者详细信息"""
        if obj.current_borrower:
            return {
                'student_name': obj.current_borrower.name,
                'student_id': obj.current_borrower.student_id,
                'student_class': obj.current_borrower.class_no,
                'borrow_date': obj.current_borrow_date.isoformat() if obj.current_borrow_date else None,
                'expected_return_date': obj.current_expected_return_date.isoformat() if obj.current_expected_return_date else None
            }
        return None
    
    def get_maintenance_count(self, obj):
        return obj.maintenancerecord_set.count()
    
    def get_last_maintenance(self, obj):
        last_maintenance = obj.maintenancerecord_set.order_by('-maintenance_date').first()
        if last_maintenance:
            return {
                'date': last_maintenance.maintenance_date.isoformat(),
                'content': last_maintenance.content,
                'personnel': last_maintenance.personnel
            }
        return None


class BorrowRecordSerializer(serializers.ModelSerializer):
    """借用记录序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_model = serializers.CharField(source='device.model', read_only=True)
    device_status = serializers.CharField(source='device.status', read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    student_class = serializers.CharField(source='student.class_no', read_only=True)
    registered_by_name = serializers.CharField(source='registered_by.name', read_only=True)
    registered_by_id = serializers.CharField(source='registered_by.user_id', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    days_borrowed = serializers.SerializerMethodField()
    borrow_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S'], required=False, allow_null=True)
    expected_return_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S'], required=False, allow_null=True)
    return_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S'], required=False, allow_null=True)
    
    class Meta:
        model = BorrowRecord
        fields = [
            'record_id', 'device', 'student', 'registered_by', 'device_name', 'device_model', 'device_status',
            'student_name', 'student_id', 'student_class', 'registered_by_name', 'registered_by_id',
            'borrow_date', 'expected_return_date', 'return_date', 'status', 'status_display', 
            'was_overdue', 'overdue_days', 'renew_count', 'notes', 'is_overdue', 'days_borrowed', 'created_at', 'updated_at'
        ]
        read_only_fields = ['record_id', 'created_at', 'updated_at']
    
    def get_is_overdue(self, obj):
        from django.utils import timezone
        # 如果当前状态是已借出且超过预期归还时间，或者曾经逾期过
        if obj.status == 'borrowed' and obj.expected_return_date < timezone.now():
            return True
        # 如果曾经逾期过，即使已归还也显示为逾期记录
        return obj.was_overdue
    
    def get_days_borrowed(self, obj):
        """
        借用天数 = min(预期归还, 实际归还或当前时间) - 借用日期（按日历天）。
        - 已归还：结束日取 预期 与 实际归还 中较早者（提前归还算实际日，超期归还不算超过预期的天数）。
        - 未归还：结束日取 min(预期, 当前时间)，即进行中按天累计且不超过预期日；避免用「此刻-借用」在时区/边界下出现负数。
        """
        from django.utils import timezone

        borrow = obj.borrow_date
        if not borrow:
            return 0
        exp = obj.expected_return_date
        if not exp:
            exp = borrow

        now = timezone.now()
        if obj.return_date:
            end = min(exp, obj.return_date)
        else:
            end = min(exp, now)

        # 按日期相减，减少同日不同时刻导致的 -1/抖动
        b_day = borrow.date() if hasattr(borrow, 'date') else borrow
        e_day = end.date() if hasattr(end, 'date') else end
        days = (e_day - b_day).days
        return max(0, days)
    
    def validate(self, attrs):
        device = attrs.get('device')
        if device and device.status != 'available':
            raise serializers.ValidationError('设备当前不可借用')
        return attrs


class BorrowExtensionRequestSerializer(serializers.ModelSerializer):
    """续借申请序列化器"""

    record_id = serializers.IntegerField(source='borrow_record.record_id', read_only=True)
    device_id = serializers.IntegerField(source='borrow_record.device.device_id', read_only=True)
    device_name = serializers.CharField(source='borrow_record.device.name', read_only=True)
    device_model = serializers.CharField(source='borrow_record.device.model', read_only=True)
    device_lab = serializers.CharField(source='borrow_record.device.lab.name', read_only=True)
    student_name = serializers.CharField(source='student.name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    teacher_name = serializers.CharField(source='teacher.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    request_type_display = serializers.CharField(source='get_request_type_display', read_only=True)

    requested_expected_return_date = serializers.DateTimeField(
        input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S']
    )

    class Meta:
        model = BorrowExtensionRequest
        fields = [
            'extension_id',
            'borrow_record', 'record_id',
            'student', 'student_name', 'student_id',
            'teacher', 'teacher_name', 'processed_by',
            'request_type', 'request_type_display',
            'request_date',
            'original_expected_return_date',
            'requested_expected_return_date',
            'reason',
            'status', 'status_display',
            'teacher_response', 'response_date',
            'send_email_notification',
            'device_id', 'device_name', 'device_model', 'device_lab',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'extension_id',
            'request_date',
            'original_expected_return_date',
            'status',
            'teacher_response',
            'response_date',
            'processed_by',
            'created_at',
            'updated_at'
        ]

    def validate(self, attrs):
        from django.utils import timezone
        from datetime import timedelta

        borrow_record = attrs.get('borrow_record')
        teacher = attrs.get('teacher')
        requested_dt = attrs.get('requested_expected_return_date')

        if not borrow_record:
            raise serializers.ValidationError('必须选择借用记录')

        if not teacher:
            raise serializers.ValidationError('必须选择负责教师')

        # 限制教师必须属于设备所属实验室（与前端教师列表保持一致）
        if hasattr(teacher, 'lab_id') and teacher.lab_id != borrow_record.device.lab_id:
            raise serializers.ValidationError('所选教师不属于该设备所属实验室')

        if borrow_record.status != 'borrowed':
            raise serializers.ValidationError('只有“已借出”的记录可以续借')

        if borrow_record.expected_return_date and borrow_record.expected_return_date < timezone.now():
            raise serializers.ValidationError('已逾期，无法续借，请先归还')

        if borrow_record.renew_count >= 2:
            raise serializers.ValidationError('该记录已达到最大续借次数（2次）')

        if requested_dt <= borrow_record.expected_return_date:
            raise serializers.ValidationError('续借后的归还时间必须晚于当前预期归还时间')

        if requested_dt - borrow_record.expected_return_date > timedelta(days=7):
            raise serializers.ValidationError('单次续借最多只能延长7天')

        pending_exists = BorrowExtensionRequest.objects.filter(
            borrow_record=borrow_record,
            status='pending'
        ).exists()
        if pending_exists:
            raise serializers.ValidationError('该借用记录已有待处理的续借申请')

        return attrs


class MaintenanceRecordSerializer(serializers.ModelSerializer):
    """维护记录序列化器"""
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_model = serializers.CharField(source='device.model', read_only=True)
    
    class Meta:
        model = MaintenanceRecord
        fields = [
            'record_id', 'device', 'device_name', 'device_model',
            'maintenance_date', 'content', 'personnel', 'cost', 'created_at'
        ]
        read_only_fields = ['record_id', 'created_at']


class LoginRecordSerializer(serializers.ModelSerializer):
    """登录记录序列化器"""
    user_name = serializers.CharField(source='user.name', read_only=True)
    user_id = serializers.CharField(source='user.user_id', read_only=True)
    
    class Meta:
        model = LoginRecord
        fields = [
            'record_id', 'user', 'user_name', 'user_id', 'login_time',
            'ip_address', 'user_agent', 'login_type', 'created_at'
        ]
        read_only_fields = ['record_id', 'created_at']


# 统计序列化器
class StatisticsSerializer(serializers.Serializer):
    """统计信息序列化器"""
    total_students = serializers.IntegerField()
    total_devices = serializers.IntegerField()
    total_labs = serializers.IntegerField()
    borrowed_devices = serializers.IntegerField()
    available_devices = serializers.IntegerField()
    overdue_borrows = serializers.IntegerField()
    maintenance_devices = serializers.IntegerField()


class LoginStatsSerializer(serializers.Serializer):
    """登录统计序列化器"""
    date = serializers.DateField()
    login_count = serializers.IntegerField()
    unique_users = serializers.IntegerField()


class CollegeSerializer(serializers.ModelSerializer):
    """学院序列化器"""
    college_id = serializers.CharField(source='id', read_only=True)
    student_count = serializers.SerializerMethodField()
    teacher_count = serializers.SerializerMethodField()
    lab_count = serializers.SerializerMethodField()
    device_count = serializers.SerializerMethodField()
    
    class Meta:
        model = College
        fields = [
            'id', 'college_id', 'name', 'description', 'dean', 'contact_phone',
            'contact_email', 'address', 'student_count', 'teacher_count', 'lab_count', 'device_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_student_count(self, obj):
        return obj.student_set.count()
    
    def get_teacher_count(self, obj):
        return obj.teacher_set.count()
    
    def get_lab_count(self, obj):
        return obj.lab_set.count()
    
    def get_device_count(self, obj):
        # 通过实验室获取设备数量
        total_devices = 0
        for lab in obj.lab_set.all():
            total_devices += lab.device_set.count()
        return total_devices


class TeacherLabAssociationSerializer(serializers.ModelSerializer):
    """教师实验室关联序列化器"""
    teacher_name = serializers.CharField(source='teacher.name', read_only=True)
    lab_name = serializers.CharField(source='lab.name', read_only=True)
    
    class Meta:
        model = TeacherLabAssociation
        fields = [
            'id', 'teacher', 'teacher_name', 'lab', 'lab_name',
            'permission_level', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class BorrowRequestSerializer(serializers.ModelSerializer):
    """借用申请序列化器"""
    student_name = serializers.CharField(source='student.name', read_only=True)
    student_id = serializers.CharField(source='student.student_id', read_only=True)
    student_class = serializers.CharField(source='student.class_no', read_only=True)
    student_phone = serializers.CharField(source='student.telephone', read_only=True)
    device_id = serializers.IntegerField(source='device.device_id', read_only=True)
    device_name = serializers.CharField(source='device.name', read_only=True)
    device_model = serializers.CharField(source='device.model', read_only=True)
    device_lab = serializers.CharField(source='device.lab.name', read_only=True)
    device_status = serializers.CharField(source='device.status', read_only=True)
    device_status_display = serializers.CharField(source='device.get_status_display', read_only=True)
    teacher_name = serializers.CharField(source='teacher.name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    expected_borrow_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d'])
    expected_return_date = serializers.DateTimeField(input_formats=['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d'])
    
    class Meta:
        model = BorrowRequest
        fields = [
            'request_id', 'student', 'student_name', 'student_id', 'student_class', 'student_phone',
            'device', 'device_id', 'device_name', 'device_model', 'device_lab', 'device_status', 'device_status_display',
            'teacher', 'teacher_name', 'request_date', 'expected_borrow_date', 'expected_return_date',
            'purpose', 'status', 'status_display', 'teacher_response', 'response_date', 'borrow_time_tag',
            'send_email_notification', 'created_at', 'updated_at'
        ]
        read_only_fields = ['request_id', 'created_at', 'updated_at']
        extra_kwargs = {
            'student': {'required': False}  # 让student字段可选
        }
    
    def validate_purpose(self, value):
        """验证借用用途"""
        if len(value.strip()) < 5:
            raise serializers.ValidationError('借用用途至少需要5个字符')
        return value
    
    def validate(self, attrs):
        """整体验证"""
        # 验证teacher字段不能为空
        teacher = attrs.get('teacher')
        if not teacher:
            raise serializers.ValidationError('必须选择负责教师')
        
        # 验证借用日期不能早于当前时间，也不能超过今日
        from django.utils import timezone
        expected_borrow_date = attrs.get('expected_borrow_date')
        expected_return_date = attrs.get('expected_return_date')

        def _to_local_aware(dt):
            if dt is None:
                return None
            if timezone.is_naive(dt):
                dt = timezone.make_aware(dt, timezone.get_current_timezone())
            return timezone.localtime(dt)

        now_local = timezone.localtime(timezone.now())
        expected_borrow_local = _to_local_aware(expected_borrow_date)
        expected_return_local = _to_local_aware(expected_return_date)

        if expected_borrow_local:
            if expected_borrow_local.date() < now_local.date():
                raise serializers.ValidationError('借用日期不能早于今天')

        if expected_return_local and expected_borrow_local:
            if expected_return_local.date() <= expected_borrow_local.date():
                raise serializers.ValidationError('归还日期必须晚于借用日期')
        
        return attrs


class MessageSerializer(serializers.ModelSerializer):
    """统一消息序列化器（包含通知和站内信）"""
    sender_name = serializers.SerializerMethodField()
    recipient_name = serializers.SerializerMethodField()
    message_type_display = serializers.SerializerMethodField()
    scope_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()
    send_email = serializers.BooleanField(write_only=True, default=False, help_text="是否发送邮件通知")
    
    class Meta:
        model = Message
        fields = [
            'message_id', 'sender', 'sender_name', 'recipient', 'recipient_name',
            'subject', 'content', 'message_type', 'message_type_display',
            'scope', 'scope_display', 'status', 'status_display',
            'borrow_request', 'published_at', 'expires_at', 'send_email',
            'email_sent', 'email_sent_at', 'email_recipients', 'is_read', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['message_id', 'sender', 'created_at', 'updated_at']
    
    def get_sender_name(self, obj):
        return obj.sender.name if obj.sender else ''
    
    def get_recipient_name(self, obj):
        return obj.recipient.name if obj.recipient else '全站'
    
    def get_message_type_display(self, obj):
        return obj.get_message_type_display()
    
    def get_scope_display(self, obj):
        return obj.get_scope_display()
    
    def get_status_display(self, obj):
        return obj.get_status_display()
    
    def get_is_read(self, obj):
        """
        个人消息 is_read 语义（避免与 MessageRead 混用导致误判）：
        - 发送方：表示「收件人是否已读」，仅依据 message.status（仅收件人标记已读时会改为 read）
        - 接收方：表示「我是否已读」，status==read 或存在当前用户的 MessageRead
        - 其他用户（如管理员查看他人往来）：表示「收件人是否已读」，与发送方一致，不采用旁观者的 MessageRead
        范围/群发通知：仅 MessageRead 表示当前用户是否已读
        """
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        user = request.user

        if obj.scope == 'individual':
            if obj.sender_id == user.id:
                return obj.status == 'read'
            if obj.recipient_id == user.id:
                if obj.status == 'read':
                    return True
                return MessageRead.objects.filter(message=obj, user=user).exists()
            return obj.status == 'read'

        return MessageRead.objects.filter(message=obj, user=user).exists()
    
    def validate(self, attrs):
        """验证消息数据"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            sender = request.user
            recipient = attrs.get('recipient')
            scope = attrs.get('scope')
            message_type = attrs.get('message_type')
            
            # 检查用户角色权限
            from .models import UserRole
            user_roles = UserRole.objects.filter(user=sender).select_related('role')
            role_names = [user_role.role.name for user_role in user_roles]
            
            # 权限控制：学生只能发送个人消息
            if '学生' in role_names or 'student' in role_names:
                if scope != 'individual':
                    raise serializers.ValidationError('学生只能发送个人消息')
                if not recipient:
                    raise serializers.ValidationError('学生发送个人消息必须指定接收者')
            
            # 禁止自己给自己发消息
            if recipient and sender == recipient:
                raise serializers.ValidationError('不能给自己发送消息')
            
            # 对于个人消息，必须指定接收者（除非是系统消息如借用申请）
            if scope == 'individual' and not recipient and message_type != 'borrow_request':
                raise serializers.ValidationError('个人消息必须指定接收者')
        
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    """通知序列化器（基于统一 Message 模型，适配前端 /notifications/*）"""

    notification_id = serializers.IntegerField(source='message_id', read_only=True)
    title = serializers.CharField(source='subject')
    notification_type = serializers.CharField()
    notification_type_display = serializers.SerializerMethodField()
    scope_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    sender_name = serializers.SerializerMethodField()
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'notification_id', 'sender', 'sender_name',
            'title', 'content',
            'notification_type', 'notification_type_display',
            'scope', 'scope_display',
            'status', 'status_display',
            'published_at', 'expires_at',
            'email_sent', 'email_sent_at',
            'is_read',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['notification_id', 'sender', 'created_at', 'updated_at']

    def _notification_to_message_type(self, notification_type: str) -> str:
        mapping = {
            'system': 'system_notice',
            'reminder': 'reminder',
            'announcement': 'announcement',
            'maintenance': 'maintenance'
        }
        return mapping.get(notification_type, notification_type)

    def _message_to_notification_type(self, message_type: str) -> str:
        reverse = {
            'system_notice': 'system'
        }
        return reverse.get(message_type, message_type)

    def get_notification_type_display(self, obj):
        return obj.get_message_type_display()

    def get_scope_display(self, obj):
        return obj.get_scope_display()

    def get_status_display(self, obj):
        return obj.get_status_display()

    def get_sender_name(self, obj):
        return obj.sender.name if obj.sender else ''

    def get_is_read(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return MessageRead.objects.filter(message=obj, user=request.user).exists()
        return False

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['notification_type'] = self._message_to_notification_type(instance.message_type)
        return data

    def validate_notification_type(self, value):
        allowed = {'system', 'reminder', 'announcement', 'maintenance'}
        if value not in allowed:
            raise serializers.ValidationError('无效的通知类型')
        return value

    def create(self, validated_data):
        notification_type = validated_data.pop('notification_type', 'system')
        validated_data['message_type'] = self._notification_to_message_type(notification_type)
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'notification_type' in validated_data:
            notification_type = validated_data.pop('notification_type')
            validated_data['message_type'] = self._notification_to_message_type(notification_type)
        return super().update(instance, validated_data)


class MessageReadSerializer(serializers.ModelSerializer):
    """消息已读记录序列化器"""
    user_name = serializers.SerializerMethodField()
    message_subject = serializers.SerializerMethodField()
    
    class Meta:
        model = MessageRead
        fields = ['read_id', 'message', 'message_subject', 'user', 'user_name', 'read_at']
        read_only_fields = ['read_id', 'read_at']
    
    def get_user_name(self, obj):
        return obj.user.name if obj.user else ''
    
    def get_message_subject(self, obj):
        return obj.message.subject if obj.message else ''


class StudentRegistrationSerializer(serializers.ModelSerializer):
    """学生注册序列化器"""
    password = serializers.CharField(write_only=True, min_length=6)
    password_confirm = serializers.CharField(write_only=True)
    verification_code = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    
    class Meta:
        model = Student
        fields = [
            'student_id', 'name', 'gender', 'birth_date', 'class_no',
            'telephone', 'in_date', 'address', 'college', 'email',
            'password', 'password_confirm', 'verification_code'
        ]
    
    def validate(self, attrs):
        # 验证密码确认
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("密码确认不匹配")
        
        # 验证验证码
        from .verification_service import get_verification_service
        email = attrs['email']
        code = attrs['verification_code']
        
        verification_service = get_verification_service()
        is_valid, message = verification_service.verify_code(email, code)
        if not is_valid:
            raise serializers.ValidationError(message)
        
        return attrs
    
    def validate_student_id(self, value):
        # 检查学号是否已存在
        if Student.objects.filter(student_id=value).exists():
            raise serializers.ValidationError("学号已存在")
        return value
    
    def validate_email(self, value):
        # 检查邮箱是否已被使用
        from .models import User, Teacher
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("邮箱已被使用")
        if Teacher.objects.filter(email=value).exists():
            raise serializers.ValidationError("邮箱已被使用")
        return value
    
    def create(self, validated_data):
        # 移除不需要的字段
        password = validated_data.pop('password')
        password_confirm = validated_data.pop('password_confirm')
        verification_code = validated_data.pop('verification_code')
        email = validated_data.pop('email')
        
        # 创建学生记录
        student = Student.objects.create(**validated_data)
        
        # 创建对应的用户账户
        from .models import User
        user = User.objects.create_user(
            user_id=student.student_id,
            username=student.student_id,
            email=email,
            name=student.name,
            password=password
        )
        
        return student


class VerificationCodeSerializer(serializers.Serializer):
    """验证码发送序列化器"""
    email = serializers.EmailField()
    purpose = serializers.CharField(default='注册验证')
    
    def validate_email(self, value):
        # 检查邮箱是否已被使用
        from .models import User, Teacher
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("邮箱已被使用")
        if Teacher.objects.filter(email=value).exists():
            raise serializers.ValidationError("邮箱已被使用")
        return value


class VerificationCodeVerifySerializer(serializers.Serializer):
    """验证码验证序列化器"""
    email = serializers.EmailField()
    code = serializers.CharField(max_length=6, min_length=6)
    
    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("验证码必须为数字")
        return value
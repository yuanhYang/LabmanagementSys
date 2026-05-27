from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.utils import timezone
from datetime import timedelta


class College(models.Model):
    """学院模型"""
    college_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="学院ID",
        validators=[RegexValidator(
            regex=r'^[A-Za-z0-9]+$',
            message='学院ID只能包含字母和数字'
        )]
    )
    name = models.CharField(max_length=100, verbose_name="学院名称")
    description = models.TextField(blank=True, null=True, verbose_name="学院描述")
    dean = models.CharField(max_length=100, blank=True, null=True, verbose_name="院长")
    contact_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name="联系电话")
    contact_email = models.EmailField(blank=True, null=True, verbose_name="联系邮箱")
    address = models.TextField(blank=True, null=True, verbose_name="学院地址")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "学院"
        verbose_name_plural = "学院"
        db_table = "college"
    
    def __str__(self):
        return f"{self.name} ({self.college_id})"


class User(AbstractUser):
    """用户模型 - 管理员用户"""
    user_id = models.CharField(
        max_length=50, 
        unique=True, 
        verbose_name="管理员ID",
        help_text="唯一的管理员标识"
    )
    name = models.CharField(max_length=100, verbose_name="姓名")
    domain_id = models.IntegerField(verbose_name="管理域", default=1)
    college = models.ForeignKey(
        College,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="所属学院"
    )
    
    # 用户状态字段
    STATUS_CHOICES = [
        ('normal', '正常'),
        ('frozen', '冻结'),
        ('banned', '禁止登录'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='normal',
        verbose_name="用户状态"
    )
    status_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="状态变更原因"
    )
    status_changed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="状态变更时间"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "用户"
        verbose_name_plural = "用户"
        db_table = "user"
    
    def __str__(self):
        return f"{self.name} ({self.user_id})"


class Role(models.Model):
    """角色模型"""
    role_id = models.AutoField(primary_key=True, verbose_name="角色ID")
    name = models.CharField(max_length=100, verbose_name="角色名")
    domain_id = models.IntegerField(verbose_name="管理域", default=1)
    parent_role = models.ForeignKey(
        'self', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name="父角色"
    )
    description = models.TextField(blank=True, verbose_name="角色描述")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "角色"
        verbose_name_plural = "角色"
        db_table = "role"
    
    def __str__(self):
        return self.name


class Permission(models.Model):
    """权限模型"""
    perm_id = models.AutoField(primary_key=True, verbose_name="权限ID")
    resource = models.CharField(max_length=100, verbose_name="资源")
    action = models.CharField(max_length=50, verbose_name="操作")
    description = models.TextField(blank=True, verbose_name="权限描述")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    
    class Meta:
        verbose_name = "权限"
        verbose_name_plural = "权限"
        db_table = "permission"
        unique_together = ['resource', 'action']
    
    def __str__(self):
        return f"{self.resource}:{self.action}"


class UserRole(models.Model):
    """用户角色关联模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="用户")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, verbose_name="角色")
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name="分配时间")
    
    class Meta:
        verbose_name = "用户角色"
        verbose_name_plural = "用户角色"
        db_table = "user_role"
        unique_together = ['user', 'role']
    
    def __str__(self):
        return f"{self.user.name} - {self.role.name}"


class RolePermission(models.Model):
    """角色权限关联模型"""
    role = models.ForeignKey(Role, on_delete=models.CASCADE, verbose_name="角色")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, verbose_name="权限")
    assigned_at = models.DateTimeField(auto_now_add=True, verbose_name="分配时间")
    
    class Meta:
        verbose_name = "角色权限"
        verbose_name_plural = "角色权限"
        db_table = "role_permission"
        unique_together = ['role', 'permission']
    
    def __str__(self):
        return f"{self.role.name} - {self.permission}"


class Lab(models.Model):
    """实验室模型"""
    lab_id = models.AutoField(primary_key=True, verbose_name="实验室ID")
    name = models.CharField(max_length=100, verbose_name="实验室名称")
    location = models.CharField(max_length=200, verbose_name="位置")
    principal = models.CharField(max_length=100, verbose_name="负责人")
    description = models.TextField(blank=True, verbose_name="实验室描述")
    college = models.ForeignKey(
        College,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="所属学院"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "实验室"
        verbose_name_plural = "实验室"
        db_table = "lab"
    
    def __str__(self):
        return self.name


class Student(models.Model):
    """学生模型"""
    GENDER_CHOICES = [
        ('M', '男'),
        ('F', '女'),
    ]
    
    student_id = models.CharField(
        max_length=20, 
        unique=True, 
        verbose_name="学号",
        validators=[RegexValidator(
            regex=r'^\d+$',
            message='学号必须为数字'
        )]
    )
    name = models.CharField(max_length=100, verbose_name="姓名")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name="性别")
    birth_date = models.DateField(verbose_name="出生日期")
    class_no = models.CharField(max_length=50, verbose_name="班级编号")
    telephone = models.CharField(
        max_length=20, 
        verbose_name="电话",
        validators=[RegexValidator(
            regex=r'^1[3-9]\d{9}$',
            message='请输入正确的手机号码'
        )]
    )
    in_date = models.DateField(verbose_name="入学时间")
    address = models.TextField(verbose_name="地址")
    college = models.ForeignKey(
        College,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="所属学院"
    )
    
    # 学生状态字段
    STATUS_CHOICES = [
        ('normal', '正常'),
        ('frozen', '冻结'),
        ('banned', '禁止登录'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='normal',
        verbose_name="学生状态"
    )
    status_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="状态变更原因"
    )
    status_changed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="状态变更时间"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "学生"
        verbose_name_plural = "学生"
        db_table = "student"
    
    def __str__(self):
        return f"{self.name} ({self.student_id})"


class Teacher(models.Model):
    """教师模型"""
    GENDER_CHOICES = [
        ('M', '男'),
        ('F', '女'),
    ]
    
    teacher_id = models.CharField(
        max_length=20, 
        unique=True, 
        verbose_name="工号",
        validators=[RegexValidator(
            regex=r'^[A-Za-z0-9]+$',
            message='工号只能包含字母和数字'
        )]
    )
    name = models.CharField(max_length=100, verbose_name="姓名")
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, verbose_name="性别")
    birth_date = models.DateField(verbose_name="出生日期")
    position = models.CharField(max_length=100, verbose_name="职位")
    college = models.ForeignKey(
        College,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="所属学院"
    )
    lab = models.ForeignKey(
        Lab,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="所属实验室"
    )
    telephone = models.CharField(
        max_length=20, 
        verbose_name="电话",
        validators=[RegexValidator(
            regex=r'^1[3-9]\d{9}$',
            message='请输入正确的手机号码'
        )]
    )
    email = models.EmailField(verbose_name="邮箱")
    hire_date = models.DateField(verbose_name="入职时间")
    address = models.TextField(verbose_name="地址")
    
    # 教师状态字段
    STATUS_CHOICES = [
        ('normal', '正常'),
        ('frozen', '冻结'),
        ('banned', '禁止登录'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='normal',
        verbose_name="教师状态"
    )
    status_reason = models.TextField(
        blank=True,
        null=True,
        verbose_name="状态变更原因"
    )
    status_changed_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="状态变更时间"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "教师"
        verbose_name_plural = "教师"
        db_table = "teacher"
    
    def __str__(self):
        return f"{self.name} ({self.teacher_id})"


class TeacherLabAssociation(models.Model):
    """教师实验室关联模型"""
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        verbose_name="教师"
    )
    lab = models.ForeignKey(
        Lab,
        on_delete=models.CASCADE,
        verbose_name="实验室"
    )
    permission_level = models.CharField(
        max_length=20,
        choices=[
            ('read', '只读'),
            ('write', '读写'),
            ('admin', '管理'),
        ],
        default='read',
        verbose_name="权限级别"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "教师实验室关联"
        verbose_name_plural = "教师实验室关联"
        db_table = "teacher_lab_association"
        unique_together = ['teacher', 'lab']
    
    def __str__(self):
        return f"{self.teacher.name} - {self.lab.name} ({self.permission_level})"


class Device(models.Model):
    """设备模型"""
    STATUS_CHOICES = [
        ('available', '可用'),
        ('borrowed', '已借出'),
        ('maintenance', '维护中'),
        ('damaged', '损坏'),
        ('retired', '已报废'),
    ]
    
    device_id = models.AutoField(primary_key=True, verbose_name="设备ID")
    name = models.CharField(max_length=100, verbose_name="设备名称")
    model = models.CharField(max_length=100, verbose_name="型号")
    purchase_date = models.DateField(verbose_name="购买日期")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='available',
        verbose_name="状态"
    )
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, verbose_name="所属实验室")
    current_borrower = models.ForeignKey(
        Student, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="当前借用者",
        help_text="当前正在借用此设备的学生"
    )
    current_borrow_date = models.DateTimeField(
        null=True, 
        blank=True,
        verbose_name="当前借用日期",
        help_text="当前借用的开始日期"
    )
    current_expected_return_date = models.DateTimeField(
        null=True, 
        blank=True,
        verbose_name="当前预期归还日期",
        help_text="当前借用的预期归还日期"
    )
    description = models.TextField(blank=True, verbose_name="设备描述")
    
    # 远程处理相关字段
    can_remote_process = models.BooleanField(
        default=False,
        verbose_name="可远程处理",
        help_text="是否可以通过系统远程申请借用"
    )
    required_position_level = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="所需职位级别",
        help_text="处理此设备借用申请所需的教师职位级别"
    )
    
    # 借用互斥锁相关字段
    allow_concurrent_borrow = models.BooleanField(
        default=False,
        verbose_name="允许并发借用",
        help_text="是否允许同一时间段内多个用户借用此设备"
    )
    max_concurrent_borrows = models.PositiveIntegerField(
        default=1,
        verbose_name="最大并发借用数",
        help_text="同一时间段内允许的最大借用数量"
    )
    borrow_conflict_check = models.BooleanField(
        default=True,
        verbose_name="启用借用冲突检查",
        help_text="是否启用借用时间冲突检查"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "设备"
        verbose_name_plural = "设备"
        db_table = "device"
    
    def __str__(self):
        return f"{self.name} ({self.model})"
    
    def check_borrow_conflict(self, start_date, end_date, exclude_request_id=None):
        """
        检查指定时间段内是否有借用冲突（超简化版本）
        
        Args:
            start_date: 借用开始时间
            end_date: 借用结束时间
            exclude_request_id: 排除的申请ID（用于更新申请时排除自身）
            
        Returns:
            tuple: (has_conflict: bool, conflicting_requests: list)
        """
        if not self.borrow_conflict_check:
            return False, []
        
        # 超简化规则：直接基于设备状态判断
        # 如果设备状态为'available'，则可以申请
        # 如果设备状态为'borrowed'，则不能申请
        if self.status == 'available':
            return False, []
        elif self.status == 'borrowed':
            # 设备已被借用，不允许新的借用申请
            return True, []
        else:
            # 其他状态（maintenance, damaged, retired等）也不能借用
            return True, []
    
    def get_available_time_slots(self, start_date, end_date, duration_hours=1):
        """
        获取指定日期范围内的可用时间段
        
        Args:
            start_date: 查询开始日期
            end_date: 查询结束日期
            duration_hours: 每个时间段的小时数
            
        Returns:
            list: 可用时间段列表
        """
        if not self.borrow_conflict_check:
            return []
        
        available_slots = []
        current_time = start_date
        
        while current_time < end_date:
            slot_end = current_time + timedelta(hours=duration_hours)
            if slot_end > end_date:
                break
                
            has_conflict, _ = self.check_borrow_conflict(current_time, slot_end)
            if not has_conflict:
                available_slots.append({
                    'start': current_time,
                    'end': slot_end
                })
            
            current_time = slot_end
        
        return available_slots


class BorrowRecord(models.Model):
    """借用记录模型"""
    STATUS_CHOICES = [
        ('borrowed', '已借出'),
        ('returned', '已归还'),
        ('overdue', '逾期'),
        ('lost', '丢失'),
    ]
    
    record_id = models.AutoField(primary_key=True, verbose_name="记录ID")
    device = models.ForeignKey(Device, on_delete=models.CASCADE, verbose_name="设备")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, verbose_name="借用人")
    registered_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        verbose_name="登记教师",
        help_text="负责登记此借用记录的教师",
        null=True,
        blank=True
    )
    borrow_date = models.DateTimeField(verbose_name="借用时间")
    expected_return_date = models.DateTimeField(verbose_name="预期归还时间")
    return_date = models.DateTimeField(null=True, blank=True, verbose_name="归还时间")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='borrowed',
        verbose_name="借用状态"
    )
    was_overdue = models.BooleanField(
        default=False,
        verbose_name="是否曾经逾期",
        help_text="记录该借用记录是否曾经逾期过"
    )
    overdue_days = models.IntegerField(
        default=0,
        verbose_name="逾期天数",
        help_text="记录逾期的天数"
    )
    renew_count = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="续借次数",
        help_text="记录已续借次数（最多2次）"
    )
    last_overdue_reminder_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="上次逾期提醒时间",
        help_text="用于逾期提醒节流（24小时内不重复提醒）"
    )
    overdue_reminder_count = models.PositiveIntegerField(
        default=0,
        verbose_name="逾期提醒次数",
        help_text="记录逾期提醒发送次数"
    )
    notes = models.TextField(blank=True, verbose_name="备注")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "借用记录"
        verbose_name_plural = "借用记录"
        db_table = "borrow_record"
    
    def __str__(self):
        return f"{self.student.name} - {self.device.name} ({self.status})"


class MaintenanceRecord(models.Model):
    """维护记录模型"""
    record_id = models.AutoField(primary_key=True, verbose_name="维护记录ID")
    device = models.ForeignKey(Device, on_delete=models.CASCADE, verbose_name="设备")
    maintenance_date = models.DateTimeField(verbose_name="维护日期")
    content = models.TextField(verbose_name="维护内容")
    personnel = models.CharField(max_length=100, verbose_name="维护人员")
    cost = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True,
        verbose_name="维护费用"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    
    class Meta:
        verbose_name = "维护记录"
        verbose_name_plural = "维护记录"
        db_table = "maintenance_record"
    
    def __str__(self):
        return f"{self.device.name} - {self.maintenance_date.strftime('%Y-%m-%d')}"


class LoginRecord(models.Model):
    """登录记录模型"""
    record_id = models.AutoField(primary_key=True, verbose_name="登录记录ID")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="用户")
    login_time = models.DateTimeField(verbose_name="登录时间")
    ip_address = models.GenericIPAddressField(verbose_name="IP地址", null=True, blank=True)
    user_agent = models.TextField(blank=True, verbose_name="用户代理")
    login_type = models.CharField(
        max_length=20,
        choices=[
            ('web', '网页登录'),
            ('api', 'API登录'),
        ],
        default='web',
        verbose_name="登录类型"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    
    class Meta:
        verbose_name = "登录记录"
        verbose_name_plural = "登录记录"
        db_table = "login_record"
        ordering = ['-login_time']
    
    def __str__(self):
        return f"{self.user.name} - {self.login_time.strftime('%Y-%m-%d %H:%M:%S')}"


class BorrowRequest(models.Model):
    """借用申请模型"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('approved', '已批准'),
        ('rejected', '已拒绝'),
        ('cancelled', '已取消'),
        ('returned', '已归还'),
    ]
    
    request_id = models.AutoField(primary_key=True, verbose_name="申请ID")
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name="申请学生"
    )
    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        verbose_name="申请设备"
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="处理教师"
    )
    request_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name="申请时间"
    )
    expected_borrow_date = models.DateTimeField(
        verbose_name="预期借用时间"
    )
    expected_return_date = models.DateTimeField(
        verbose_name="预期归还时间"
    )
    purpose = models.TextField(
        verbose_name="借用目的"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="申请状态"
    )
    teacher_response = models.TextField(
        blank=True,
        null=True,
        verbose_name="教师回复"
    )
    response_date = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="处理时间"
    )
    # 添加时间标签字段
    borrow_time_tag = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name="借用时间标签"
    )
    
    # 邮件发送选项
    send_email_notification = models.BooleanField(
        default=True, 
        verbose_name="发送邮件通知",
        help_text="状态变更时是否发送邮件通知给学生"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "借用申请"
        verbose_name_plural = "借用申请"
        db_table = "borrow_request"
        ordering = ['-request_date']
    
    def can_change_status(self, new_status):
        """
        检查申请是否可以变更为指定状态
        
        Args:
            new_status: 目标状态
            
        Returns:
            tuple: (can_change: bool, error_message: str)
        """
        current_status = self.status
        
        # 终态保护：已取消和已归还的申请不能有任何改变
        if current_status in ['cancelled', 'returned']:
            return False, f"申请状态为'{self.get_status_display()}'，无法进行任何修改"
        
        # 互斥状态检查：已批准和已拒绝是互斥的
        if current_status in ['approved', 'rejected'] and new_status in ['approved', 'rejected']:
            if current_status == new_status:
                return False, f"申请已经是'{self.get_status_display()}'状态"
            else:
                return False, f"申请已为'{self.get_status_display()}'状态，无法变更为'{self._get_status_display(new_status)}'"
        
        # 状态转换规则检查
        valid_transitions = {
            'pending': ['approved', 'rejected', 'cancelled'],
            'approved': ['returned'],  # 已批准只能变为已归还
            'rejected': [],  # 已拒绝是终态，不能转换为其他状态
            'cancelled': [],  # 已取消是终态，不能转换为其他状态
            'returned': []  # 已归还是终态，不能转换为其他状态
        }
        
        if new_status not in valid_transitions.get(current_status, []):
            return False, f"无法从'{self.get_status_display()}'状态变更为'{self._get_status_display(new_status)}'"
        
        return True, ""
    
    def _get_status_display(self, status_value):
        """获取状态值的显示名称"""
        status_map = dict(self.STATUS_CHOICES)
        return status_map.get(status_value, status_value)
    
    def is_final_state(self):
        """检查是否为终态（不可再变更的状态）"""
        return self.status in ['cancelled', 'rejected', 'returned']
    
    def is_processed_state(self):
        """检查是否为已处理状态（已批准或已拒绝）"""
        return self.status in ['approved', 'rejected']
    
    def can_edit(self):
        """检查申请是否可以编辑（只有待处理状态可以编辑）"""
        return self.status == 'pending'
    
    def can_delete(self):
        """检查申请是否可以删除（只有待处理状态可以删除）"""
        return self.status == 'pending'
    
    def __str__(self):
        return f"{self.student.name} - {self.device.name} ({self.get_status_display()})"


class BorrowExtensionRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('approved', '已批准'),
        ('rejected', '已拒绝'),
        ('cancelled', '已取消'),
    ]

    REQUEST_TYPE_CHOICES = [
        ('apply', '学生申请'),
        ('direct', '直接延长'),
    ]

    extension_id = models.AutoField(primary_key=True, verbose_name="续借申请ID")
    borrow_record = models.ForeignKey(
        BorrowRecord,
        on_delete=models.CASCADE,
        related_name='extension_requests',
        verbose_name="关联借用记录"
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name="申请学生"
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="处理教师"
    )
    processed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="处理人用户"
    )
    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPE_CHOICES,
        default='apply',
        verbose_name="续借类型"
    )
    request_date = models.DateTimeField(auto_now_add=True, verbose_name="申请时间")
    original_expected_return_date = models.DateTimeField(verbose_name="原预期归还时间")
    requested_expected_return_date = models.DateTimeField(verbose_name="申请归还时间")
    reason = models.TextField(verbose_name="续借原因")
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name="申请状态"
    )
    teacher_response = models.TextField(blank=True, null=True, verbose_name="教师回复")
    response_date = models.DateTimeField(null=True, blank=True, verbose_name="处理时间")
    send_email_notification = models.BooleanField(
        default=True,
        verbose_name="发送邮件通知",
        help_text="状态变更时是否发送邮件通知"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        verbose_name = "续借申请"
        verbose_name_plural = "续借申请"
        db_table = "borrow_extension_request"
        ordering = ['-request_date']

    def __str__(self):
        return f"{self.student.name} - {self.borrow_record.device.name} ({self.get_status_display()})"


class Message(models.Model):
    """统一消息模型（包含通知和站内信）"""
    message_id = models.AutoField(primary_key=True, verbose_name="消息ID")
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name="发送者"
    )
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_messages',
        null=True,
        blank=True,
        verbose_name="接收者"
    )
    subject = models.CharField(max_length=200, verbose_name="主题")
    content = models.TextField(verbose_name="内容")
    
    # 消息类型
    MESSAGE_TYPE_CHOICES = [
        ('borrow_request', '借用请求'),
        ('system_notice', '系统通知'),
        ('personal', '个人消息'),
        ('reminder', '提醒消息'),
        ('announcement', '公告通知'),
        ('maintenance', '维护通知'),
    ]
    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPE_CHOICES,
        default='personal',
        verbose_name="消息类型"
    )
    
    # 消息范围（用于通知类消息）
    SCOPE_CHOICES = [
        ('all', '全站通知'),
        ('students', '学生通知'),
        ('teachers', '教师通知'),
        ('admins', '管理员通知'),
        ('individual', '个人消息'),
    ]
    scope = models.CharField(
        max_length=20,
        choices=SCOPE_CHOICES,
        default='individual',
        verbose_name="消息范围"
    )
    
    # 消息状态
    STATUS_CHOICES = [
        ('unread', '未读'),
        ('read', '已读'),
        ('archived', '已归档'),
        ('draft', '草稿'),
        ('published', '已发布'),
        ('recalled', '已撤回'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='unread',
        verbose_name="消息状态"
    )
    
    # 关联的借用请求（如果是借用请求消息）
    borrow_request = models.ForeignKey(
        BorrowRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="关联借用请求"
    )
    
    # 发布时间（用于通知类消息）
    published_at = models.DateTimeField(null=True, blank=True, verbose_name="发布时间")
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name="过期时间")
    
    # 邮件发送选项和状态
    send_email = models.BooleanField(default=False, verbose_name="发送邮件通知")
    email_sent = models.BooleanField(default=False, verbose_name="邮件已发送")
    email_sent_at = models.DateTimeField(null=True, blank=True, verbose_name="邮件发送时间")
    email_recipients = models.TextField(
        blank=True, 
        null=True, 
        verbose_name="邮件收件人",
        help_text="JSON格式存储邮件收件人列表，为空时发送给所有相关用户"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")
    
    class Meta:
        verbose_name = "消息"
        verbose_name_plural = "消息"
        db_table = "message"
        ordering = ['-created_at']
    
    def is_read_by_user(self, user):
        """检查消息是否已被指定用户阅读"""
        return MessageRead.objects.filter(message=self, user=user).exists()
    
    def mark_as_read_by_user(self, user):
        """标记消息已被指定用户阅读"""
        MessageRead.objects.get_or_create(
            message=self,
            user=user,
            defaults={'read_at': timezone.now()}
        )
        
        # 如果是个人消息且接收者标记为已读，同时更新消息状态
        if self.scope == 'individual' and self.recipient == user:
            self.status = 'read'
            self.save()
    
    def __str__(self):
        return f"{self.subject} - {self.sender.name} -> {self.recipient.name if self.recipient else '全站'}"


class MessageRead(models.Model):
    """消息已读记录"""
    read_id = models.AutoField(primary_key=True, verbose_name="已读记录ID")
    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='read_records',
        verbose_name="消息"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='message_reads',
        verbose_name="用户"
    )
    read_at = models.DateTimeField(auto_now_add=True, verbose_name="阅读时间")
    
    class Meta:
        verbose_name = "消息已读记录"
        verbose_name_plural = "消息已读记录"
        db_table = "message_read"
        unique_together = ['message', 'user']
    
    def __str__(self):
        return f"{self.user.name} - {self.message.subject}"
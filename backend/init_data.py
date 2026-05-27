#!/usr/bin/env python
"""
数据初始化脚本 - 只创建管理员和基础数据
"""
import os
import sys
import django

# 添加项目路径到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main_backend.settings')
django.setup()

from user_management.models import User, Role, Permission, Lab, Student, Teacher, Device, College, TeacherLabAssociation, BorrowRequest
from user_management.utils import PermissionManager
from user_management.auth_utils import build_default_password
from django.contrib.auth.hashers import make_password

def create_initial_data():
    """创建初始数据"""
    print("开始创建初始数据...")
    
    # 创建学院数据
    print("创建学院数据...")
    colleges_data = [
        {
            'college_id': 'CS001',
            'name': '计算机学院',
            'description': '计算机科学与技术学院',
            'dean': '张教授',
            'contact_phone': '010-12345678',
            'contact_email': 'cs@university.edu',
            'address': '计算机楼'
        },
        {
            'college_id': 'SE001',
            'name': '软件学院',
            'description': '软件工程学院',
            'dean': '李教授',
            'contact_phone': '010-87654321',
            'contact_email': 'se@university.edu',
            'address': '软件楼'
        },
        {
            'college_id': 'EE001',
            'name': '电子工程学院',
            'description': '电子工程学院',
            'dean': '王教授',
            'contact_phone': '010-11223344',
            'contact_email': 'ee@university.edu',
            'address': '电子楼'
        },
    ]
    
    colleges = {}
    for college_data in colleges_data:
        college, created = College.objects.get_or_create(
            college_id=college_data['college_id'],
            defaults=college_data
        )
        colleges[college_data['college_id']] = college
        if created:
            print(f"✅ 创建学院: {college.name}")
        else:
            print(f"学院已存在: {college.name}")
    
    # 创建/修正管理员用户
    created = False
    try:
        admin_user = User.objects.get(user_id='admin001')
    except User.DoesNotExist:
        # 兼容：如果存在 username=admin 的用户（例如其它脚本创建），复用并修正为 admin001
        try:
            admin_user = User.objects.get(username='admin')
        except User.DoesNotExist:
            admin_user = User(user_id='admin001')
            created = True

    needs_update = created

    if admin_user.user_id != 'admin001':
        admin_user.user_id = 'admin001'
        needs_update = True

    if admin_user.username != 'admin':
        admin_user.username = 'admin'
        needs_update = True
    if admin_user.name != '系统管理员':
        admin_user.name = '系统管理员'
        needs_update = True
    if admin_user.email != 'admin@example.com':
        admin_user.email = 'admin@example.com'
        needs_update = True
    if not admin_user.is_active:
        admin_user.is_active = True
        needs_update = True
    if not admin_user.is_staff:
        admin_user.is_staff = True
        needs_update = True
    if not admin_user.is_superuser:
        admin_user.is_superuser = True
        needs_update = True
    if getattr(admin_user, 'domain_id', None) != 1:
        admin_user.domain_id = 1
        needs_update = True
    if admin_user.college_id != colleges['CS001'].id:
        admin_user.college = colleges['CS001']
        needs_update = True

    if created:
        admin_user.password = make_password('admin123')

    if needs_update:
        admin_user.save()
        if created:
            print("✅ 创建管理员用户: admin001")
        else:
            print("✅ 管理员用户已存在，已更新为超级管理员权限")
    else:
        print("管理员用户已存在")
    
    # 创建默认角色和权限
    print("创建默认角色和权限")
    PermissionManager.create_default_roles_and_permissions()
    
    # 为管理员用户分配超级管理员角色
    PermissionManager.assign_role_to_user(admin_user, '超级管理员')
    print("✅ 为管理员分配超级管理员角色")
    
    # 创建实验室
    print("创建实验室...")
    labs_data = [
        {
            'name': '计算机基础实验室',
            'location': '教学楼A101',
            'principal': '李老师',
            'description': '计算机基础实验室',
            'college': colleges['CS001']
        },
        {
            'name': '软件工程实验室',
            'location': '教学楼A102',
            'principal': '王老师',
            'description': '软件工程实验室',
            'college': colleges['SE001']
        },
        {
            'name': '网络技术实验室',
            'location': '教学楼B201',
            'principal': '张老师',
            'description': '网络技术实验室',
            'college': colleges['EE001']
        },
        {
            'name': '人工智能实验室',
            'location': '教学楼C301',
            'principal': '刘老师',
            'description': 'AI算法实验室',
            'college': colleges['CS001']
        },
    ]
    
    labs = {}
    for lab_data in labs_data:
        lab, created = Lab.objects.get_or_create(
            name=lab_data['name'],
            defaults=lab_data
        )
        labs[lab_data['name']] = lab
        if created:
            print(f"✅ 创建实验室: {lab.name}")
        else:
            print(f"实验室已存在: {lab.name}")

    # 创建示例教师
    print("创建示例教师...")
    teacher_role, _ = Role.objects.get_or_create(
        name='教师',
        defaults={'description': '教师用户角色'}
    )

    teachers_data = [
        {
            'teacher_id': 'T0001',
            'name': '李老师',
            'gender': 'M',
            'birth_date': '1985-06-15',
            'position': '讲师',
            'college': colleges['CS001'],
            'lab': labs['计算机基础实验室'],
            'telephone': '13800000001',
            'email': 'teacher_li@example.com',
            'hire_date': '2015-09-01',
            'address': '教学楼A'
        },
        {
            'teacher_id': 'T0002',
            'name': '王老师',
            'gender': 'M',
            'birth_date': '1982-03-20',
            'position': '副教授',
            'college': colleges['SE001'],
            'lab': labs['软件工程实验室'],
            'telephone': '13800000002',
            'email': 'teacher_wang@example.com',
            'hire_date': '2012-09-01',
            'address': '教学楼A'
        },
        {
            'teacher_id': 'T0003',
            'name': '张老师',
            'gender': 'M',
            'birth_date': '1979-11-05',
            'position': '教授',
            'college': colleges['EE001'],
            'lab': labs['网络技术实验室'],
            'telephone': '13800000003',
            'email': 'teacher_zhang@example.com',
            'hire_date': '2008-09-01',
            'address': '教学楼B'
        },
        {
            'teacher_id': 'T0004',
            'name': '刘老师',
            'gender': 'F',
            'birth_date': '1988-02-12',
            'position': '讲师',
            'college': colleges['CS001'],
            'lab': labs['人工智能实验室'],
            'telephone': '13800000004',
            'email': 'teacher_liu@example.com',
            'hire_date': '2018-09-01',
            'address': '教学楼C'
        },
    ]

    for teacher_data in teachers_data:
        teacher, teacher_created = Teacher.objects.get_or_create(
            teacher_id=teacher_data['teacher_id'],
            defaults=teacher_data
        )
        if teacher_created:
            print(f"✅ 创建教师: {teacher.name} ({teacher.teacher_id})")
        else:
            print(f"教师已存在: {teacher.name} ({teacher.teacher_id})")

        user, user_created = User.objects.get_or_create(
            user_id=teacher.teacher_id,
            defaults={
                'username': teacher.teacher_id,
                'name': teacher.name,
                'email': teacher.email,
                'password': make_password(build_default_password(teacher.teacher_id)),
                'is_active': True,
                'is_staff': False,
                'is_superuser': False,
                'domain_id': 1,
                'college': teacher.college
            }
        )
        if user_created:
            print(f"✅ 创建教师账号: {user.user_id} / {teacher.teacher_id}")
        else:
            print(f"教师账号已存在: {user.user_id} / {teacher.teacher_id}")

        PermissionManager.assign_role_to_user(user, teacher_role.name)

        if teacher.lab:
            TeacherLabAssociation.objects.get_or_create(
                teacher=teacher,
                lab=teacher.lab,
                defaults={'permission_level': 'admin'}
            )

            if teacher.lab.principal != teacher.name:
                teacher.lab.principal = teacher.name
                teacher.lab.save()
    print("创建示例设备...")
    devices_data = [
        {
            'name': '联想ThinkPad笔记本',
            'model': 'ThinkPad E15',
            'purchase_date': '2024-01-01',
            'status': 'available',
            'lab': labs['计算机基础实验室'],
            'description': '笔记本电脑设备',
            'can_remote_process': True,
            'required_position_level': '教授'
        },
        {
            'name': 'Dell台式机',
            'model': 'OptiPlex 7090',
            'purchase_date': '2024-01-15',
            'status': 'available',
            'lab': labs['计算机基础实验室'],
            'description': '台式电脑设备',
            'can_remote_process': True,
            'required_position_level': '副教授'
        },
        {
            'name': '华为服务器',
            'model': 'FusionServer 2288H V5',
            'purchase_date': '2024-02-01',
            'status': 'available',
            'lab': labs['软件工程实验室'],
            'description': '服务器设备',
            'can_remote_process': False,
            'required_position_level': '教授'
        },
        {
            'name': 'Cisco交换机',
            'model': 'Catalyst 2960',
            'purchase_date': '2024-02-15',
            'status': 'available',
            'lab': labs['网络技术实验室'],
            'description': '网络设备',
            'can_remote_process': True,
            'required_position_level': '讲师'
        },
    ]
    
    for device_data in devices_data:
        device, created = Device.objects.get_or_create(
            name=device_data['name'],
            model=device_data['model'],
            defaults=device_data
        )
        if created:
            print(f"✅ 创建设备: {device.name}")
        else:
            print(f"设备已存在: {device.name}")
    
    print("\n初始数据创建完成！")
    print("\n登录信息:")
    print("管理员:")
    print("  用户名: admin")
    print("  密码: admin123")
    print("\n注意: 学生可通过注册功能创建；系统已初始化示例教师账号（默认密码为工号）")
    print("\nAPI文档地址:")
    print("Swagger UI: http://localhost:8000/swagger/")
    print("ReDoc: http://localhost:8000/redoc/")

if __name__ == "__main__":
    create_initial_data()
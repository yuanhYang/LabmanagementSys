from django.core.management.base import BaseCommand

from user_management.models import User, Role, College, Lab, Student, Teacher
from user_management.utils import PermissionManager
from user_management.auth_utils import build_default_password


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('--admin-username', default='admin')
        parser.add_argument('--admin-password', default='admin123')
        parser.add_argument('--teacher-username', default='t001')
        parser.add_argument('--student-username', default='20240001')
        parser.add_argument('--student-password', default='123456')
        parser.add_argument('--force', action='store_true', help='recreate some objects if they already exist')

    def handle(self, *args, **options):
        PermissionManager.create_default_roles_and_permissions()

        college, _ = College.objects.get_or_create(
            college_id='C001',
            defaults={
                'name': '计算机学院',
                'description': 'Seed 数据',
                'dean': '王院长',
                'contact_phone': '020-000000',
                'contact_email': 'college@example.com',
                'address': '示例地址',
            },
        )

        lab, _ = Lab.objects.get_or_create(
            name='实验室A',
            defaults={
                'location': 'A-101',
                'principal': '张老师',
                'description': 'Seed 数据',
                'college': college,
            },
        )

        admin_username = options['admin_username']
        admin_password = options['admin_password']
        admin_user_id = 'admin001'

        admin_user, created = User.objects.get_or_create(
            username=admin_username,
            defaults={
                'user_id': admin_user_id,
                'name': '管理员',
                'email': 'admin@example.com',
                'domain_id': 1,
                'is_staff': True,
                'is_superuser': True,
                'is_active': True,
                'college': college,
            },
        )
        if created or options['force']:
            admin_user.user_id = admin_user_id
            admin_user.name = '管理员'
            admin_user.email = 'admin@example.com'
            admin_user.is_staff = True
            admin_user.is_superuser = True
            admin_user.is_active = True
            admin_user.college = college
            admin_user.set_password(admin_password)
            admin_user.save()

        PermissionManager.assign_role_to_user(admin_user, '管理员')

        teacher_username = options['teacher_username']
        teacher_id = 'T001'
        teacher_password = build_default_password(teacher_id)

        teacher_user, created = User.objects.get_or_create(
            username=teacher_username,
            defaults={
                'user_id': teacher_id,
                'name': '张老师',
                'email': 't001@example.com',
                'domain_id': 1,
                'is_active': True,
                'college': college,
            },
        )
        if created or options['force']:
            teacher_user.user_id = teacher_id
            teacher_user.name = '张老师'
            teacher_user.email = 't001@example.com'
            teacher_user.is_active = True
            teacher_user.college = college
            teacher_user.set_password(teacher_password)
            teacher_user.save()

        PermissionManager.assign_role_to_user(teacher_user, '教师')

        teacher, created = Teacher.objects.get_or_create(
            teacher_id=teacher_id,
            defaults={
                'name': '张老师',
                'gender': 'M',
                'birth_date': '1985-01-01',
                'position': '讲师',
                'college': college,
                'lab': lab,
                'telephone': '13800000001',
                'email': 't001@example.com',
                'hire_date': '2020-09-01',
                'address': '示例地址',
                'status': 'normal',
            },
        )
        if (not created) and options['force']:
            teacher.name = '张老师'
            teacher.college = college
            teacher.lab = lab
            teacher.email = 't001@example.com'
            teacher.status = 'normal'
            teacher.save()

        student_username = options['student_username']
        student_password = options['student_password']
        student_id = student_username

        student_user, created = User.objects.get_or_create(
            username=student_username,
            defaults={
                'user_id': student_id,
                'name': '李同学',
                'email': 's1@example.com',
                'domain_id': 1,
                'is_active': True,
                'college': college,
            },
        )
        if created or options['force']:
            student_user.user_id = student_id
            student_user.name = '李同学'
            student_user.email = 's1@example.com'
            student_user.is_active = True
            student_user.college = college
            student_user.set_password(student_password)
            student_user.save()

        PermissionManager.assign_role_to_user(student_user, '学生')

        student, created = Student.objects.get_or_create(
            student_id=student_id,
            defaults={
                'name': '李同学',
                'gender': 'M',
                'birth_date': '2005-01-01',
                'class_no': '计算机2024-1',
                'telephone': '13800000002',
                'in_date': '2024-09-01',
                'address': '示例地址',
                'college': college,
                'status': 'normal',
            },
        )
        if (not created) and options['force']:
            student.name = '李同学'
            student.college = college
            student.status = 'normal'
            student.save()

        Device.objects.get_or_create(
            name='设备 1',
            model='MODEL-1001',
            defaults={
                'purchase_date': '2024-01-01',
                'status': 'available',
                'lab': lab,
                'description': 'Seed 数据',
                'allow_concurrent_borrow': False,
                'max_concurrent_borrows': 1,
                'borrow_conflict_check': True,
            },
        )

        Device.objects.get_or_create(
            name='设备 2(可并发)',
            model='MODEL-1002',
            defaults={
                'purchase_date': '2024-01-01',
                'status': 'available',
                'lab': lab,
                'description': 'Seed 数据',
                'allow_concurrent_borrow': True,
                'max_concurrent_borrows': 2,
                'borrow_conflict_check': True,
            },
        )

        self.stdout.write(self.style.SUCCESS('seed_data 完成'))
        self.stdout.write('账号:')
        self.stdout.write(f"  admin: {admin_username}/{admin_password}")
        self.stdout.write(f"  teacher: {teacher_username}/{teacher_password}")
        self.stdout.write(f"  student: {student_username}/{student_password}")

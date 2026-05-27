from django.core.management.base import BaseCommand
from user_management.models import User, Student, Teacher, UserRole, Role


class Command(BaseCommand):
    help = '检查和修复用户角色分配'

    def add_arguments(self, parser):
        parser.add_argument('--user-id', type=str, help='指定用户ID')
        parser.add_argument('--fix', action='store_true', help='自动修复角色分配')

    def handle(self, *args, **options):
        user_id = options.get('user_id')
        fix = options.get('fix', False)
        
        if user_id:
            users = User.objects.filter(user_id=user_id)
        else:
            users = User.objects.all()
        
        for user in users:
            self.stdout.write(f"\n检查用户: {user.user_id} ({user.name})")
            
            # 检查当前角色
            current_roles = UserRole.objects.filter(user=user)
            role_names = [ur.role.name for ur in current_roles]
            self.stdout.write(f"当前角色: {', '.join(role_names) if role_names else '无'}")
            
            # 检查是否为学生
            is_student = Student.objects.filter(student_id=user.user_id).exists()
            # 检查是否为教师
            is_teacher = Teacher.objects.filter(teacher_id=user.user_id).exists()
            
            self.stdout.write(f"学生记录: {'是' if is_student else '否'}")
            self.stdout.write(f"教师记录: {'是' if is_teacher else '否'}")
            
            if fix:
                # 自动修复角色分配
                if is_student and '学生' not in role_names:
                    student_role, created = Role.objects.get_or_create(
                        name='学生',
                        defaults={'description': '学生用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=student_role)
                    self.stdout.write(f"✓ 已分配学生角色")
                
                if is_teacher and '教师' not in role_names:
                    teacher_role, created = Role.objects.get_or_create(
                        name='教师',
                        defaults={'description': '教师用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=teacher_role)
                    self.stdout.write(f"✓ 已分配教师角色")
                
                # 如果既不是学生也不是教师，分配管理员角色
                if not is_student and not is_teacher and '管理员' not in role_names:
                    admin_role, created = Role.objects.get_or_create(
                        name='管理员',
                        defaults={'description': '管理员用户角色'}
                    )
                    UserRole.objects.get_or_create(user=user, role=admin_role)
                    self.stdout.write(f"✓ 已分配管理员角色")
        
        self.stdout.write(self.style.SUCCESS('\n用户角色检查完成！'))

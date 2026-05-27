from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, RoleViewSet, PermissionViewSet, StudentViewSet, TeacherViewSet,
    LabViewSet, DeviceViewSet, BorrowRecordViewSet, MaintenanceRecordViewSet,
    StatisticsViewSet, CollegeViewSet, TeacherLabAssociationViewSet, BorrowRequestViewSet,
    BorrowExtensionRequestViewSet, MessageViewSet, NotificationViewSet
)
from .registration_views import (
    send_verification_code, verify_code, student_register,
    get_colleges, check_email_availability, check_student_id_availability
)

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'roles', RoleViewSet)
router.register(r'permissions', PermissionViewSet)
router.register(r'students', StudentViewSet)
router.register(r'teachers', TeacherViewSet)
router.register(r'labs', LabViewSet)
router.register(r'devices', DeviceViewSet)
router.register(r'borrow-records', BorrowRecordViewSet)
router.register(r'maintenance-records', MaintenanceRecordViewSet)
router.register(r'statistics', StatisticsViewSet, basename='statistics')
router.register(r'colleges', CollegeViewSet)
router.register(r'teacher-lab-associations', TeacherLabAssociationViewSet)
router.register(r'borrow-requests', BorrowRequestViewSet)
router.register(r'borrow-extension-requests', BorrowExtensionRequestViewSet)
router.register(r'messages', MessageViewSet)
router.register(r'notifications', NotificationViewSet, basename='notifications')

urlpatterns = [
    path('', include(router.urls)),
    
    # 注册相关API
    path('auth/send-verification-code/', send_verification_code, name='send_verification_code'),
    path('auth/verify-code/', verify_code, name='verify_code'),
    path('auth/register/', student_register, name='student_register'),
    path('auth/colleges/', get_colleges, name='get_colleges'),
    path('auth/check-email/', check_email_availability, name='check_email_availability'),
    path('auth/check-student-id/', check_student_id_availability, name='check_student_id_availability'),
]
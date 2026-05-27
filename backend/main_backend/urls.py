"""
URL configuration for main_backend project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include, re_path
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from django.conf import settings
from django.http import JsonResponse

# Swagger配置
schema_view = get_schema_view(
    openapi.Info(
        title="TEST_LAB 实验室设备管理系统 API",
        default_version='v1.0.0',
        description="""
        # TEST_LAB 实验室设备管理系统 API 文档
        
        这是一个基于 **Django + DRF + Vue.js** 的现代化实验室设备管理系统。
        
        ## 🏗️ 系统架构
        
        ```
        浏览器 → Nginx反向代理 → 前端静态资源 (Vue.js)
                      ↓
                  后端API服务器 (Django + DRF)
                      ↓
                数据库 (MySQL) + 缓存 (Redis)
        ```
        
        ## 🚀 技术栈
        
        ### 后端技术
        - **Django 5.2.7**: Web框架
        - **Django REST Framework**: API开发
        - **MySQL 8.0**: 主数据库
        - **Redis 7**: 缓存和任务队列
        - **Celery**: 异步任务处理
        - **uWSGI**: WSGI服务器
        
        ### 前端技术
        - **Vue.js 3.5**: 前端框架
        - **TypeScript**: 类型安全
        - **Element Plus**: UI组件库
        - **Vite**: 构建工具
        - **Axios**: HTTP客户端
        
        ## 📋 功能模块
        
        ### 1. 👥 用户管理
        - **用户认证**: 登录/注册/Token管理
        - **角色权限**: 管理员/教师/学生角色
        - **权限控制**: 基于角色的访问控制
        
        ### 2. 🎓 学生管理
        - **学生信息**: CRUD操作
        - **学生搜索**: 按姓名/学号搜索
        - **借用历史**: 学生设备借用记录
        
        ### 3. 👨‍🏫 教师管理
        - **教师信息**: 教师档案管理
        - **实验室分配**: 教师-实验室关联
        - **审批权限**: 设备借用审批
        
        ### 4. 🏢 学院管理
        - **学院信息**: 学院基础信息
        - **学院统计**: 学生/设备统计
        
        ### 5. 🏛️ 实验室管理
        - **实验室信息**: 实验室基础信息
        - **设备清单**: 实验室设备列表
        - **教师分配**: 实验室负责人管理
        
        ### 6. 🔧 设备管理
        - **设备信息**: 设备档案管理
        - **设备状态**: 可用/借用/维护/损坏
        - **设备分类**: 按类型/实验室分类
        - **维护记录**: 设备维护历史
        
        ### 7. 📝 借用管理
        - **借用申请**: 学生设备借用申请
        - **审批流程**: 教师审批流程
        - **借用记录**: 完整的借用历史
        - **归还管理**: 设备归还处理
        - **逾期管理**: 逾期提醒和处理
        
        ### 8. 💬 消息系统
        - **站内信**: 系统消息通知
        - **邮件通知**: 邮件提醒功能
        - **消息类型**: 系统通知/个人消息/提醒
        
        ### 9. 📊 统计分析
        - **仪表板**: 系统概览统计
        - **设备统计**: 设备状态分布
        - **借用统计**: 借用趋势分析
        - **用户统计**: 用户活跃度统计
        
        ## 🔐 认证授权
        
        ### Token认证
        大部分API端点需要Token认证：
        
        1. **获取Token**: `POST /api/users/login/`
        2. **使用Token**: 在请求头中添加 `Authorization: Token <your_token>`
        3. **刷新Token**: `POST /api/users/refresh/`
        
        ### 权限说明
        - **管理员**: 所有权限
        - **教师**: 设备管理、借用审批
        - **学生**: 设备查看、借用申请
        
        ## 📡 API端点
        
        ### 认证相关
        - `POST /api/auth/send-verification-code/` - 发送验证码
        - `POST /api/auth/verify-code/` - 验证验证码
        - `POST /api/auth/register/` - 学生注册
        - `POST /api/users/login/` - 用户登录
        - `POST /api/users/logout/` - 用户登出
        - `GET /api/users/me/` - 获取当前用户信息
        - `PUT /api/users/me/` - 更新当前用户信息
        
        ### 用户管理
        - `GET /api/users/` - 获取用户列表
        - `POST /api/users/` - 创建用户
        - `GET /api/users/{id}/` - 获取用户详情
        - `PUT /api/users/{id}/` - 更新用户信息
        - `DELETE /api/users/{id}/` - 删除用户

        ### 角色/权限
        - `GET /api/roles/` - 角色列表
        - `GET /api/permissions/` - 权限列表
        
        ### 学生/教师
        - `GET /api/students/` - 学生列表
        - `GET /api/teachers/` - 教师列表

        ### 实验室/学院
        - `GET /api/labs/` - 实验室列表
        - `GET /api/colleges/` - 学院列表
        - `GET /api/teacher-lab-associations/` - 教师-实验室关联

        ### 设备管理
        - `GET /api/devices/` - 获取设备列表
        - `POST /api/devices/` - 创建设备
        - `GET /api/devices/{id}/` - 获取设备详情
        - `PUT /api/devices/{id}/` - 更新设备信息
        - `DELETE /api/devices/{id}/` - 删除设备
        
        ### 借用管理
        - `GET /api/borrow-requests/` - 借用申请列表
        - `POST /api/borrow-requests/` - 创建借用申请
        - `GET /api/borrow-requests/{id}/` - 借用申请详情
        - `POST /api/borrow-requests/{id}/approve/` - 批准申请
        - `POST /api/borrow-requests/{id}/reject/` - 拒绝申请
        - `POST /api/borrow-requests/{id}/cancel/` - 取消申请
        - `POST /api/borrow-requests/{id}/return_device/` - 标记申请已归还

        - `GET /api/borrow-records/` - 借用记录列表
        - `POST /api/borrow-records/` - 登记借用（教师）
        - `POST /api/borrow-records/{id}/return_device/` - 归还设备（教师）

        ### 维护记录
        - `GET /api/maintenance-records/` - 维护记录列表

        ### 消息/通知
        - `GET /api/messages/` - 消息列表
        - `GET /api/messages/unread_count/` - 未读数量
        - `POST /api/messages/mark_all_read/` - 全部标记已读

        - `GET /api/notifications/` - 通知列表（前端 /notifications/* 对齐）
        - `GET /api/notifications/unread_count/` - 通知未读数量
        - `POST /api/notifications/mark_all_read/` - 通知全部标记已读

        ### 统计
        - `GET /api/statistics/` - 系统统计

        ## 🧪 本地初始化与自动化测试

        - 初始化数据（开发环境）：`python manage.py seed_data`
        - 快速功能测试（服务启动后）：`python smoke_test_api.py`
        
        ## 🐳 部署信息
        
        ### Docker部署
        - **前端**: Vue.js + Nginx
        - **后端**: Django + uWSGI
        - **数据库**: MySQL 8.0
        - **缓存**: Redis 7
        - **代理**: Nginx反向代理
        
        ### 访问地址
        - **API文档**: `/swagger/` 或 `/redoc/`
        - **前端应用**: `/`
        - **管理后台**: `/admin/`
        
        ## 📞 技术支持
        
        如有问题，请联系系统管理员或查看部署文档。
        """,
        terms_of_service="https://www.example.com/terms/",
        contact=openapi.Contact(
            name="TEST_LAB 技术支持",
            email="admin@testlab.com",
            url="https://testlab.com"
        ),
        license=openapi.License(
            name="MIT License",
            url="https://opensource.org/licenses/MIT"
        ),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
    patterns=[
        path('api/', include('user_management.urls')),
    ],
)

# 健康检查视图
def health_check(request):
    return JsonResponse({'status': 'healthy', 'service': 'TEST_LAB Backend'})

urlpatterns = [
    # path('admin/', admin.site.urls),
    path('api/', include('user_management.urls')),
    path('api/agent/', include('agent.urls')),
    
    # 健康检查
    path('health/', health_check, name='health-check'),
    
    # Swagger文档路由
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

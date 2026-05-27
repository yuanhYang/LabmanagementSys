from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="用户管理系统 API",
        default_version='v1',
        description="""
        这是一个基于Django + DRF的用户管理系统API文档。
        
        ## 功能特性
        
        ### 1. 用户管理
        - 管理员用户注册/登录
        - 角色权限管理
        - 用户角色分配
        
        ### 2. 学生管理
        - 学生信息管理
        - 学生借用历史查询
        - 学生信息搜索
        
        ### 3. 设备管理
        - 设备信息管理
        - 设备状态管理
        - 设备借用历史
        - 设备维护记录
        
        ### 4. 实验室管理
        - 实验室信息管理
        - 实验室设备查询
        
        ### 5. 借用管理
        - 设备借用记录
        - 借用状态管理
        - 逾期记录查询
        - 设备归还
        
        ### 6. 统计功能
        - 仪表板统计
        - 设备状态分布
        - 借用趋势分析
        
        ## 认证说明
        
        大部分API端点需要Token认证。请先通过 `/api/users/login/` 获取Token，
        然后在请求头中添加 `Authorization: Token <your_token>`。
        
        ## 数据库模型说明
        
        - **User**: 管理员用户
        - **Role**: 角色
        - **Permission**: 权限
        - **Student**: 学生
        - **Lab**: 实验室
        - **Device**: 设备
        - **BorrowRecord**: 借用记录
        - **MaintenanceRecord**: 维护记录
        """,
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="admin@example.com"),
        license=openapi.License(name="MIT License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

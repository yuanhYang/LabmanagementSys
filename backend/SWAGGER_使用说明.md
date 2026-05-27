# Swagger API 文档使用说明

## 🎉 项目已完成！

您的Django + DRF用户管理系统已经成功创建，并集成了Swagger API文档管理。

## 📋 系统功能

### 1. 用户管理
- ✅ 管理员用户注册/登录
- ✅ 角色权限管理
- ✅ 用户角色分配

### 2. 学生管理
- ✅ 学生信息管理
- ✅ 学生借用历史查询
- ✅ 学生信息搜索

### 3. 设备管理
- ✅ 设备信息管理
- ✅ 设备状态管理
- ✅ 设备借用历史
- ✅ 设备维护记录

### 4. 实验室管理
- ✅ 实验室信息管理
- ✅ 实验室设备查询

### 5. 借用管理
- ✅ 设备借用记录
- ✅ 借用状态管理
- ✅ 逾期记录查询
- ✅ 设备归还

### 6. 统计功能
- ✅ 仪表板统计
- ✅ 设备状态分布
- ✅ 借用趋势分析

## 🌐 访问地址

### API文档
- **Swagger UI**: http://localhost:8000/swagger/
- **ReDoc**: http://localhost:8000/redoc/

### API端点
- **API基础URL**: http://localhost:8000/api/

#### 认证相关
- `POST /api/users/login/` - 用户登录
- `POST /api/users/logout/` - 用户登出

#### 用户管理
- `GET /api/users/` - 获取用户列表
- `POST /api/users/` - 创建用户
- `GET /api/users/{id}/` - 获取用户详情
- `PUT /api/users/{id}/` - 更新用户
- `DELETE /api/users/{id}/` - 删除用户
- `POST /api/users/{id}/assign_role/` - 分配角色

#### 角色管理
- `GET /api/roles/` - 获取角色列表
- `POST /api/roles/` - 创建角色
- `POST /api/roles/{id}/assign_permission/` - 分配权限

#### 权限管理
- `GET /api/permissions/` - 获取权限列表
- `POST /api/permissions/` - 创建权限

#### 学生管理
- `GET /api/students/` - 获取学生列表
- `POST /api/students/` - 创建学生
- `GET /api/students/{id}/` - 获取学生详情
- `GET /api/students/{id}/borrow_history/` - 获取学生借用历史

#### 实验室管理
- `GET /api/labs/` - 获取实验室列表
- `POST /api/labs/` - 创建实验室
- `GET /api/labs/{id}/devices/` - 获取实验室设备

#### 设备管理
- `GET /api/devices/` - 获取设备列表
- `POST /api/devices/` - 创建设备
- `GET /api/devices/{id}/borrow_history/` - 获取设备借用历史
- `GET /api/devices/{id}/maintenance_history/` - 获取设备维护历史

#### 借用记录管理
- `GET /api/borrow-records/` - 获取借用记录列表
- `POST /api/borrow-records/` - 创建借用记录
- `POST /api/borrow-records/{id}/return_device/` - 归还设备
- `GET /api/borrow-records/overdue/` - 获取逾期记录

#### 维护记录管理
- `GET /api/maintenance-records/` - 获取维护记录列表
- `POST /api/maintenance-records/` - 创建维护记录

#### 统计功能
- `GET /api/statistics/dashboard/` - 获取仪表板统计
- `GET /api/statistics/device_status_distribution/` - 获取设备状态分布
- `GET /api/statistics/borrow_trends/` - 获取借用趋势

## 🔐 登录信息

### 测试用户
- **管理员**: admin / admin123 (超级管理员权限)
- **教师**: teacher / teacher123 (教师权限)
- **学生**: student / student123 (学生权限)

### 权限说明
- **管理员**: 拥有所有权限，可以管理用户、学生、设备、借用记录等
- **教师**: 拥有教学管理权限，可以管理学生、设备借用等
- **学生**: 拥有基础查看权限，可以查看自己的信息和借用记录

## 📊 初始数据

系统已自动创建以下测试数据：

### 实验室 (4个)
- 计算机实验室1 (教学楼A101)
- 计算机实验室2 (教学楼A102)
- 网络实验室 (教学楼B201)
- 人工智能实验室 (教学楼C301)

### 学生 (4个)
- 张三 (2024001) - 计算机2024-1
- 李四 (2024002) - 计算机2024-1
- 王五 (2024003) - 软件2024-1
- 赵六 (2024004) - 网络2024-1

### 设备 (6个)
- 联想笔记本电脑 (ThinkPad E15) - 可用
- 戴尔台式机 (OptiPlex 7090) - 可用
- 华为平板 (MatePad Pro) - 可用
- MacBook Pro (MacBook Pro 14) - 可用
- 网络交换机 (Cisco Catalyst 2960) - 可用
- 服务器 (Dell PowerEdge R740) - 维护中

## 🚀 使用步骤

### 1. 启动服务器
```bash
cd backend
python manage.py runserver
```

### 2. 访问Swagger文档
打开浏览器访问: http://localhost:8000/swagger/

### 3. 获取认证Token
1. 在Swagger界面中找到 `/api/users/login/` 端点
2. 点击 "Try it out"
3. 输入用户名和密码：
   ```json
   {
     "username": "admin",
     "password": "admin123"
   }
   ```
4. 点击 "Execute"
5. 复制返回的Token

### 4. 设置认证
1. 在Swagger界面右上角点击 "Authorize" 按钮
2. 在Token字段中输入：`Token <your_token>`
3. 点击 "Authorize"

### 5. 测试API
现在您可以测试所有API端点了！

## 📝 API使用示例

### 1. 用户管理API

#### 用户登录
```json
POST /api/users/login/
{
  "username": "admin",
  "password": "admin123"
}

// 返回数据
{
  "token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b",
  "user": {
    "id": 1,
    "user_id": "admin001",
    "username": "admin",
    "name": "系统管理员",
    "email": "admin@example.com",
    "domain_id": 1,
    "is_active": true,
    "is_staff": true,
    "is_superuser": true,
    "roles": [
      {
        "role_id": 1,
        "name": "超级管理员",
        "description": "拥有所有权限"
      }
    ],
    "permissions": [
      {
        "perm_id": 1,
        "resource": "user",
        "action": "create",
        "description": "创建用户"
      }
      // ... 更多权限
    ],
    "created_at": "2024-12-20T10:00:00Z",
    "updated_at": "2024-12-20T10:00:00Z"
  }
}
```

#### 获取用户列表
```json
GET /api/users/

// 返回数据
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "user_id": "admin001",
      "username": "admin",
      "name": "系统管理员",
      "email": "admin@example.com",
      "domain_id": 1,
      "is_active": true,
      "is_staff": true,
      "is_superuser": true,
      "roles": [...],
      "permissions": [...],
      "created_at": "2024-12-20T10:00:00Z",
      "updated_at": "2024-12-20T10:00:00Z"
    }
  ]
}
```

### 2. 学生管理API

#### 创建学生
```json
POST /api/students/
{
  "student_id": "2024005",
  "name": "新学生",
  "gender": "M",
  "birth_date": "2000-05-01",
  "class_no": "计算机2024-2",
  "telephone": "13800138004",
  "in_date": "2024-09-01",
  "address": "北京市海淀区"
}

// 返回数据
{
  "id": 5,
  "student_id": "2024005",
  "name": "新学生",
  "gender": "M",
  "gender_display": "男",
  "birth_date": "2000-05-01",
  "class_no": "计算机2024-2",
  "telephone": "13800138004",
  "in_date": "2024-09-01",
  "address": "北京市海淀区",
  "borrow_count": 0,
  "total_borrows": 0,
  "current_borrows": [],
  "overdue_count": 0,
  "created_at": "2024-12-20T10:00:00Z",
  "updated_at": "2024-12-20T10:00:00Z"
}
```

#### 获取学生列表
```json
GET /api/students/

// 返回数据
{
  "count": 4,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "student_id": "2024001",
      "name": "张三",
      "gender": "M",
      "gender_display": "男",
      "birth_date": "2000-01-01",
      "class_no": "计算机2024-1",
      "telephone": "13800138000",
      "in_date": "2024-09-01",
      "address": "北京市朝阳区",
      "borrow_count": 2,
      "total_borrows": 2,
      "current_borrows": [
        {
          "record_id": 1,
          "device": 1,
          "student": 1,
          "device_name": "联想笔记本电脑",
          "device_model": "ThinkPad E15",
          "device_status": "borrowed",
          "student_name": "张三",
          "student_id": "2024001",
          "student_class": "计算机2024-1",
          "borrow_date": "2024-12-20T10:00:00Z",
          "expected_return_date": "2024-12-27T18:00:00Z",
          "return_date": null,
          "status": "borrowed",
          "status_display": "已借出",
          "notes": "用于课程设计",
          "is_overdue": false,
          "days_borrowed": 1,
          "created_at": "2024-12-20T10:00:00Z",
          "updated_at": "2024-12-20T10:00:00Z"
        }
      ],
      "overdue_count": 0,
      "created_at": "2024-12-20T10:00:00Z",
      "updated_at": "2024-12-20T10:00:00Z"
    }
  ]
}
```

### 3. 设备管理API

#### 创建设备
```json
POST /api/devices/
{
  "name": "新设备",
  "model": "Model X",
  "purchase_date": "2024-12-01",
  "lab": 1,
  "description": "新设备描述"
}

// 返回数据
{
  "device_id": 7,
  "name": "新设备",
  "model": "Model X",
  "purchase_date": "2024-12-01",
  "status": "available",
  "status_display": "可用",
  "lab": 1,
  "lab_name": "计算机实验室1",
  "lab_location": "教学楼A101",
  "description": "新设备描述",
  "borrow_count": 0,
  "current_borrower": null,
  "maintenance_count": 0,
  "last_maintenance": null,
  "created_at": "2024-12-20T10:00:00Z",
  "updated_at": "2024-12-20T10:00:00Z"
}
```

#### 获取设备列表
```json
GET /api/devices/

// 返回数据
{
  "count": 6,
  "next": null,
  "previous": null,
  "results": [
    {
      "device_id": 1,
      "name": "联想笔记本电脑",
      "model": "ThinkPad E15",
      "purchase_date": "2024-01-01",
      "status": "borrowed",
      "status_display": "已借出",
      "lab": 1,
      "lab_name": "计算机实验室1",
      "lab_location": "教学楼A101",
      "description": "用于编程教学",
      "borrow_count": 3,
      "current_borrower": {
        "student_name": "张三",
        "student_id": "2024001",
        "borrow_date": "2024-12-20T10:00:00Z",
        "expected_return_date": "2024-12-27T18:00:00Z"
      },
      "maintenance_count": 1,
      "last_maintenance": {
        "date": "2024-12-15T09:00:00Z",
        "content": "系统更新",
        "personnel": "李技术员"
      },
      "created_at": "2024-12-20T10:00:00Z",
      "updated_at": "2024-12-20T10:00:00Z"
    }
  ]
}
```

### 4. 借用管理API

#### 创建借用记录
```json
POST /api/borrow-records/
{
  "device": 1,
  "student": 1,
  "borrow_date": "2024-12-20T10:00:00Z",
  "expected_return_date": "2024-12-27T18:00:00Z",
  "notes": "用于课程设计"
}

// 返回数据
{
  "record_id": 1,
  "device": 1,
  "student": 1,
  "device_name": "联想笔记本电脑",
  "device_model": "ThinkPad E15",
  "device_status": "borrowed",
  "student_name": "张三",
  "student_id": "2024001",
  "student_class": "计算机2024-1",
  "borrow_date": "2024-12-20T10:00:00Z",
  "expected_return_date": "2024-12-27T18:00:00Z",
  "return_date": null,
  "status": "borrowed",
  "status_display": "已借出",
  "notes": "用于课程设计",
  "is_overdue": false,
  "days_borrowed": 1,
  "created_at": "2024-12-20T10:00:00Z",
  "updated_at": "2024-12-20T10:00:00Z"
}
```

#### 获取借用记录列表
```json
GET /api/borrow-records/

// 返回数据
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "record_id": 1,
      "device": 1,
      "student": 1,
      "device_name": "联想笔记本电脑",
      "device_model": "ThinkPad E15",
      "device_status": "borrowed",
      "student_name": "张三",
      "student_id": "2024001",
      "student_class": "计算机2024-1",
      "borrow_date": "2024-12-20T10:00:00Z",
      "expected_return_date": "2024-12-27T18:00:00Z",
      "return_date": null,
      "status": "borrowed",
      "status_display": "已借出",
      "notes": "用于课程设计",
      "is_overdue": false,
      "days_borrowed": 1,
      "created_at": "2024-12-20T10:00:00Z",
      "updated_at": "2024-12-20T10:00:00Z"
    }
  ]
}
```

### 5. 统计API

#### 获取仪表板统计
```json
GET /api/statistics/dashboard/

// 返回数据
{
  "total_students": 4,
  "total_devices": 6,
  "total_labs": 4,
  "borrowed_devices": 2,
  "available_devices": 3,
  "overdue_borrows": 0,
  "maintenance_devices": 1
}
```

#### 获取设备状态分布
```json
GET /api/statistics/device_status_distribution/

// 返回数据
[
  {"status": "available", "count": 3},
  {"status": "borrowed", "count": 2},
  {"status": "maintenance", "count": 1}
]
```

#### 获取借用趋势
```json
GET /api/statistics/borrow_trends/

// 返回数据
[
  {"date": "2024-12-15", "count": 2},
  {"date": "2024-12-16", "count": 1},
  {"date": "2024-12-17", "count": 3}
]
```

## 🔧 技术栈

- **后端框架**: Django 5.2.7
- **API框架**: Django REST Framework 3.15.2
- **API文档**: drf-yasg 1.21.7
- **数据库**: MySQL
- **认证**: Token Authentication
- **跨域**: django-cors-headers

## 📁 项目结构

```
backend/
├── main_backend/           # Django项目配置
│   ├── settings.py        # 项目设置
│   ├── urls.py           # 主URL配置
│   └── swagger.py        # Swagger配置
├── user_management/       # 用户管理应用
│   ├── models.py         # 数据模型
│   ├── serializers.py    # 序列化器
│   ├── views.py          # 视图集
│   └── urls.py           # URL路由
├── init_data.py          # 数据初始化脚本
└── requirements.txt      # 依赖包
```

## 🔐 权限管理说明

### 角色权限分配

#### 超级管理员 (admin)
- **权限**: 所有权限
- **可访问**: 所有API端点
- **Token**: 登录后获得完整权限

#### 管理员 (teacher)
- **权限**: 教学管理权限
- **可访问**: 
  - 学生管理: 查看、创建、更新
  - 设备管理: 查看、借用管理
  - 实验室管理: 查看
  - 借用管理: 创建、查看、更新、归还
- **限制**: 无法管理用户和系统设置

#### 学生 (student)
- **权限**: 基础查看权限
- **可访问**:
  - 学生信息: 查看自己的信息
  - 设备信息: 查看可用设备
  - 借用记录: 查看自己的借用记录
- **限制**: 无法创建、修改、删除数据

### 权限验证流程
```
1. 用户登录 → 获取Token
2. 请求API → 携带Token
3. 系统验证 → 检查用户角色
4. 权限检查 → 验证资源权限
5. 返回数据 → 根据权限过滤
```

## 📊 API返回数据说明

### 用户信息字段
- `id`: 用户ID
- `user_id`: 管理员ID
- `username`: 用户名
- `name`: 姓名
- `email`: 邮箱
- `domain_id`: 管理域
- `is_active`: 是否激活
- `is_staff`: 是否管理员
- `is_superuser`: 是否超级用户
- `roles`: 用户角色列表
- `permissions`: 用户权限列表
- `created_at`: 创建时间
- `updated_at`: 更新时间

### 学生信息字段
- `id`: 学生ID
- `student_id`: 学号
- `name`: 姓名
- `gender`: 性别 (M/F)
- `gender_display`: 性别显示 (男/女)
- `birth_date`: 出生日期
- `class_no`: 班级编号
- `telephone`: 电话
- `in_date`: 入学时间
- `address`: 地址
- `borrow_count`: 借用次数
- `total_borrows`: 总借用次数
- `current_borrows`: 当前借用记录
- `overdue_count`: 逾期次数
- `created_at`: 创建时间
- `updated_at`: 更新时间

### 设备信息字段
- `device_id`: 设备ID
- `name`: 设备名称
- `model`: 型号
- `purchase_date`: 购买日期
- `status`: 状态 (available/borrowed/maintenance/damaged/retired)
- `status_display`: 状态显示 (可用/已借出/维护中/损坏/已报废)
- `lab`: 实验室ID
- `lab_name`: 实验室名称
- `lab_location`: 实验室位置
- `description`: 设备描述
- `borrow_count`: 借用次数
- `current_borrower`: 当前借用者信息
- `maintenance_count`: 维护次数
- `last_maintenance`: 最后维护信息
- `created_at`: 创建时间
- `updated_at`: 更新时间

### 借用记录字段
- `record_id`: 记录ID
- `device`: 设备ID
- `student`: 学生ID
- `device_name`: 设备名称
- `device_model`: 设备型号
- `device_status`: 设备状态
- `student_name`: 学生姓名
- `student_id`: 学号
- `student_class`: 班级
- `borrow_date`: 借用日期
- `expected_return_date`: 预期归还日期
- `return_date`: 归还日期
- `status`: 借用状态 (borrowed/returned/overdue/lost)
- `status_display`: 状态显示 (已借出/已归还/逾期/丢失)
- `notes`: 备注
- `is_overdue`: 是否逾期
- `days_borrowed`: 借用天数
- `created_at`: 创建时间
- `updated_at`: 更新时间

## 🎯 主要特性

1. **完整的CRUD操作** - 所有模型都支持增删改查
2. **Token认证** - 安全的API认证机制
3. **Swagger文档** - 自动生成的API文档
4. **数据验证** - 完整的数据验证和错误处理
5. **搜索过滤** - 支持多条件搜索和过滤
6. **统计功能** - 丰富的统计和报表功能
7. **权限管理** - 基于角色的权限控制
8. **完整信息返回** - API返回详细的关联数据
9. **状态显示** - 提供中文状态显示
10. **统计计算** - 自动计算借用次数、逾期等统计信息

## 🔍 故障排除

### 1. 服务器启动失败
- 检查MySQL服务是否运行
- 确认数据库连接配置正确
- 运行 `python manage.py migrate` 创建数据库表

### 2. Swagger页面无法访问
- 确认服务器正在运行
- 检查端口8000是否被占用
- 确认drf-yasg已正确安装

### 3. API认证失败
- 确认Token格式正确：`Token <your_token>`
- 检查Token是否过期
- 重新登录获取新Token

## 📞 技术支持

如有问题，请检查：
1. 服务器日志输出
2. 数据库连接状态
3. 依赖包安装情况
4. 配置文件设置

---

🎉 **恭喜！您的用户管理系统已经成功部署并可以使用了！**

# 实验室设备管理系统

基于Vue 3 + Element Plus + TypeScript构建的现代化实验室设备管理系统，提供完整的设备管理、学生管理、借用记录和统计功能。

## 🚀 功能特性

### 核心功能
- **设备管理**: 设备的增删改查、状态管理、维护记录
- **学生管理**: 学生信息管理、借用历史查询
- **实验室管理**: 实验室信息管理、设备分布查看
- **借用管理**: 设备借用记录、归还管理、逾期提醒
- **统计仪表板**: 数据统计、趋势分析、状态分布

### 技术特性
- 🎨 现代化UI设计，基于Element Plus组件库
- 📱 响应式布局，支持各种屏幕尺寸
- 🔐 基于Token的身份认证
- 📊 实时数据统计和可视化
- 🔍 强大的搜索和过滤功能
- 📝 完整的CRUD操作

## 🛠️ 技术栈

- **前端框架**: Vue 3 + TypeScript
- **UI组件库**: Element Plus
- **路由管理**: Vue Router 4
- **HTTP客户端**: Axios
- **构建工具**: Vite
- **后端API**: Django REST Framework

## 📦 安装和运行

### 环境要求
- Node.js 16+
- npm 或 yarn

### 安装依赖
```bash
npm install
```

### 启动开发服务器
```bash
npm run dev
```

### 构建生产版本
```bash
npm run build
```

## 🔧 配置说明

### 后端API配置
系统默认连接的后端地址为 `http://localhost:8000`，如需修改，请编辑 `src/api/index.ts` 文件中的 `baseURL` 配置。

### 认证配置
系统使用Token认证，登录成功后Token会自动保存到localStorage中。

## 📱 页面功能

### 1. 登录页面
- 支持用户名/密码登录
- 提供测试账号信息
- 自动跳转到管理页面

### 2. 仪表板
- 系统统计概览
- 设备状态分布图表
- 借用趋势分析
- 快速操作入口

### 3. 设备管理
- 设备列表查看和搜索
- 设备详情查看
- 设备信息编辑
- 设备状态管理

### 4. 学生管理
- 学生信息管理
- 学生借用历史
- 班级信息管理

### 5. 实验室管理
- 实验室信息管理
- 实验室设备查看
- 设备分布统计

### 6. 借用记录
- 借用记录管理
- 设备归还操作
- 逾期记录查询
- 借用统计

## 🔐 测试账号

系统提供以下测试账号：

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 管理员 | admin | admin123 | 所有权限 |
| 教师 | teacher | teacher123 | 教学管理权限 |
| 学生 | student | student123 | 基础查看权限 |

## 📊 API接口

系统基于RESTful API设计，主要接口包括：

### 认证接口
- `POST /api/users/login/` - 用户登录
- `POST /api/users/logout/` - 用户登出

### 设备管理
- `GET /api/devices/` - 获取设备列表
- `POST /api/devices/` - 创建设备
- `PUT /api/devices/{id}/` - 更新设备
- `DELETE /api/devices/{id}/` - 删除设备

### 学生管理
- `GET /api/students/` - 获取学生列表
- `POST /api/students/` - 创建学生
- `PUT /api/students/{id}/` - 更新学生
- `DELETE /api/students/{id}/` - 删除学生

### 借用管理
- `GET /api/borrow-records/` - 获取借用记录
- `POST /api/borrow-records/` - 创建借用记录
- `POST /api/borrow-records/{id}/return_device/` - 归还设备

### 统计接口
- `GET /api/statistics/dashboard/` - 获取仪表板统计
- `GET /api/statistics/device_status_distribution/` - 设备状态分布
- `GET /api/statistics/borrow_trends/` - 借用趋势

## 🎨 界面预览

### 登录页面
- 现代化登录界面
- 渐变背景设计
- 测试账号提示

### 管理界面
- 侧边栏导航
- 响应式布局
- 数据表格展示
- 统计图表可视化

## 🔧 开发说明

### 项目结构
```
src/
├── api/                 # API接口定义
├── components/          # 组件库
├── views/              # 页面组件
├── router/             # 路由配置
└── main.ts            # 应用入口
```

### 组件说明
- `DeviceManagement.vue` - 主管理页面
- `Dashboard.vue` - 统计仪表板
- `DeviceList.vue` - 设备列表
- `StudentList.vue` - 学生列表
- `BorrowRecordList.vue` - 借用记录列表

### 状态管理
系统使用Vue 3的Composition API进行状态管理，通过reactive和ref创建响应式数据。

## 🚀 部署说明

### 生产环境构建
```bash
npm run build
```

构建完成后，将 `dist` 目录部署到Web服务器即可。

### Nginx配置示例
```nginx
server {
    listen 80;
    server_name your-domain.com;
    root /path/to/dist;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
}
```

## 📝 更新日志

### v1.0.0 (2024-12-20)
- ✨ 初始版本发布
- 🎨 完整的UI界面设计
- 📊 统计仪表板功能
- 🔐 用户认证系统
- 📱 响应式布局支持

## 📞 技术支持

如有问题或建议，请通过以下方式联系：

- 查看API文档: http://localhost:8000/swagger/
- 检查控制台错误信息
- 确认后端服务是否正常运行

## 📄 许可证

本项目采用MIT许可证，详情请查看LICENSE文件。

---

🎉 **感谢使用实验室设备管理系统！**
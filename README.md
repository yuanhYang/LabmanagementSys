# 🧪 TEST_LAB 实验室设备管理系统

<div align="center">

![Vue.js](https://img.shields.io/badge/Vue.js-3.5-4FC08D?style=for-the-badge&logo=vue.js)
![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-3178C6?style=for-the-badge&logo=typescript)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python)
![Docker](https://img.shields.io/badge/Docker-20.10-2496ED?style=for-the-badge&logo=docker)

**现代化的实验室设备管理系统，基于 Vue.js + Django 构建**

[🚀 快速开始](#-快速开始) • [📖 文档](#-文档) • [🏗️ 架构](#️-系统架构) • [🐳 部署](#-docker部署)

</div>

## 📋 目录

- [🎯 项目简介](#-项目简介)
- [✨ 功能特性](#-功能特性)
- [🏗️ 系统架构](#️-系统架构)
- [🚀 技术栈](#-技术栈)
- [📦 项目结构](#-项目结构)
- [🚀 快速开始](#-快速开始)
- [🐳 Docker部署](#-docker部署)
- [🔧 开发指南](#-开发指南)
- [📡 API文档](#-api文档)
- [🧪 测试](#-测试)
- [📊 监控](#-监控)
- [🤝 贡献指南](#-贡献指南)
- [📄 许可证](#-许可证)

## 🎯 项目简介

TEST_LAB 是一个现代化的实验室设备管理系统，专为高校实验室设计，提供完整的设备借用、管理、统计功能。系统采用前后端分离架构，支持多角色权限管理，具备完善的审批流程和消息通知机制。

### 🎯 设计目标

- **高效管理**: 简化设备借用流程，提高管理效率
- **用户友好**: 现代化的UI设计，良好的用户体验
- **安全可靠**: 完善的权限控制和数据安全保护
- **可扩展性**: 模块化设计，易于功能扩展
- **高性能**: 基于Docker的微服务架构，支持高并发

## ✨ 功能特性

### 👥 用户管理
- 🔐 **多角色认证**: 管理员、教师、学生三种角色
- 🛡️ **权限控制**: 基于角色的细粒度权限管理
- 📧 **邮件验证**: 注册邮箱验证和密码重置
- 🔄 **Token认证**: DRF Token（请求头 `Authorization: Token <token>`）

### 🎓 学生管理
- 📝 **学生档案**: 完整的学生信息管理
- 🔍 **智能搜索**: 支持姓名、学号多维度搜索
- 📊 **借用统计**: 个人借用历史和统计
- 🏫 **学院管理**: 学生按学院分类管理

### 👨‍🏫 教师管理
- 👤 **教师档案**: 教师基础信息管理
- 🏛️ **实验室分配**: 教师-实验室关联管理
- ✅ **审批权限**: 设备借用申请审批
- 📈 **管理统计**: 教师管理数据统计

### 🏛️ 实验室管理
- 🏢 **实验室信息**: 实验室基础信息维护
- 🔧 **设备清单**: 实验室设备清单管理
- 👨‍🏫 **负责人管理**: 实验室负责人分配
- 📊 **使用统计**: 实验室使用情况统计

### 🔧 设备管理
- 📋 **设备档案**: 完整的设备信息管理
- 🔄 **状态管理**: 可用/借用/维护/损坏状态
- 🏷️ **分类管理**: 按类型、实验室分类
- 🔧 **维护记录**: 设备维护历史记录
- 📊 **统计分析**: 设备使用情况分析

### 📝 借用管理
- 📝 **借用申请**: 学生设备借用申请
- ✅ **审批流程**: 教师审批流程管理
- 📚 **借用记录**: 完整的借用历史记录
- 🔄 **归还管理**: 设备归还处理
- ⏰ **逾期管理**: 逾期提醒和处理机制

### 💬 消息系统
- 📨 **站内信**: 系统内部消息通知
- 📧 **邮件通知**: 邮件提醒功能
- 🏷️ **消息分类**: 系统通知/个人消息/提醒
- 📊 **消息统计**: 消息发送和阅读统计

### 📊 统计分析
- 📈 **仪表板**: 系统概览和关键指标
- 🔧 **设备统计**: 设备状态分布统计
- 📊 **借用统计**: 借用趋势和模式分析
- 👥 **用户统计**: 用户活跃度和行为分析

## 🏗️ 系统架构

### 整体架构图

```mermaid
flowchart TD
    A[浏览器] --> B[Nginx 服务器<br/>（反向代理）]
    B -- 请求初始页面 --> C[前端静态资源<br/>（HTML/CSS/JS）]
    C --> B
    B --> A
    
    A -- 发起API请求<br/>（如 /api/users） --> B
    B -- 代理转发请求 --> D[后端应用服务器<br/>（处理业务逻辑）]
    D -- 返回JSON数据 --> B
    B -- 返回响应 --> A
    
    D --> E[MySQL 数据库]
    D --> F[Redis 缓存]
    D --> G[Celery 任务队列]
```

## 🧩 核心数据关系（非常重要）

系统的数据是“自上而下”组织的：**学院/实验室属于基础数据，需要提前配置**，后续用户与资产都依赖它们。

```mermaid
erDiagram
  COLLEGE ||--o{ LAB : has
  COLLEGE ||--o{ STUDENT : has
  COLLEGE ||--o{ TEACHER : has
  LAB ||--o{ DEVICE : has
  USER }o--|| COLLEGE : belongs_to
  TEACHER }o--|| LAB : belongs_to

  COLLEGE {
    int id
    string college_id
    string name
  }
  LAB {
    int lab_id
    string name
    int college_id(FK)
  }
  DEVICE {
    int device_id
    string name
    int lab_id(FK)
  }
  STUDENT {
    int id
    string student_id
    int college_id(FK)
  }
  TEACHER {
    int id
    string teacher_id
    int college_id(FK)
    int lab_id(FK)
  }
  USER {
    int id
    string user_id
    int college_id(FK)
  }
```

### 初始化顺序建议

- **1) 创建学院（College）**：作为基础组织结构（通常是提前设计好的固定数据）。
- **2) 创建实验室（Lab）并绑定学院**。
- **3) 创建设备（Device）并绑定实验室**。
- **4) 创建教师/学生档案并绑定学院（以及教师可选绑定实验室）**。

开发环境可直接使用：

```bash
python manage.py seed_data
```

#### Windows 提示

如果出现 `ModuleNotFoundError: No module named 'django'`，说明没有激活虚拟环境或没有安装依赖：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```

### 技术架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   前端 (Vue.js)  │    │   后端 (Django)  │    │   数据库 (MySQL) │
│                 │    │                 │    │                 │
│ • Vue 3.5       │    │ • Django 5.2    │    │ • MySQL 8.0     │
│ • TypeScript    │    │ • DRF           │    │ • 主数据库       │
│ • Element Plus  │    │ • uWSGI         │    │                 │
│ • Vite          │    │ • Celery        │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   缓存 (Redis)   │
                    │                 │
                    │ • Redis 7       │
                    │ • 缓存存储       │
                    │ • 任务队列       │
                    └─────────────────┘
```

## 🚀 技术栈

### 前端技术
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue.js | 3.5.22 | 前端框架 |
| TypeScript | 5.9.3 | 类型安全 |
| Element Plus | 2.11.4 | UI组件库 |
| Vite | 7.1.7 | 构建工具 |
| Axios | 1.12.2 | HTTP客户端 |
| Vue Router | 4.5.1 | 路由管理 |
| @vueuse/core | ^13 | 组合式工具（认证布局断点等） |

登录页与注册页 UI 在 **Element Plus** 基础上采用「左品牌区 + 右表单区」分栏与轻量进入动效，设计思路参考开源项目 [xadmin-client](https://github.com/nineaiyu/xadmin-client)（vue-pure-admin 系）；动效使用自写 `@keyframes` 与 CSS 变量（`frontend/src/styles/auth-tokens.css`），未全量引入 animate.css 以控制包体。

### 后端技术
| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.12.9 | 编程语言 |
| Django | 5.2.7 | Web框架 |
| Django REST Framework | 3.16.1 | API开发 |
| MySQL | 8.0 | 主数据库 |
| Redis | 7 | 缓存和任务队列 |
| Celery | 5.5.3 | 异步任务处理 |
| uWSGI(Linux) | 2.0.23 | WSGI服务器 | 

### 开发工具
| 工具 | 版本 | 用途 |
|------|------|------|
| Docker | 20.10+ | 容器化 |
| Docker Compose | 2.0+ | 服务编排 |
| Nginx | 1.24+ | 反向代理 |
| ESLint | 9.22.0 | 代码检查 |
| Prettier | 3.4.2 | 代码格式化 |

## 📦 项目结构

```
TEST_LAB/
├── 📁 frontend/                 # 前端项目
│   ├── 📁 src/                  # 源代码
│   │   ├── 📁 api/              # API接口
│   │   ├── 📁 components/       # Vue组件
│   │   ├── 📁 views/            # 页面视图
│   │   ├── 📁 router/           # 路由配置
│   │   └── 📁 utils/            # 工具函数
│   ├── 📁 public/               # 静态资源
│   ├── 📁 dist/                 # 构建输出
│   ├── 📄 package.json          # 依赖配置
│   ├── 📄 vite.config.ts        # Vite配置
│   ├── 📄 Dockerfile            # Docker配置
│   └── 📄 nginx.conf            # Nginx配置
│
├── 📁 backend/                  # Django 后端（项目根目录，与 Docker build context 一致）
│   ├── 📁 main_backend/         # 主配置（settings / urls / wsgi）
│   ├── 📁 user_management/      # 用户与业务应用
│   ├── 📁 agent/                # AI Agent（SSE 等）
│   ├── 📁 templates/            # 邮件模板
│   ├── 📄 manage.py             # Django 管理脚本
│   ├── 📄 requirements.txt      # Python 依赖
│   ├── 📄 Dockerfile            # 后端镜像
│   └── 📄 uwsgi.ini             # uWSGI 配置
│
├── 📁 nginx/                    # Nginx配置
│   └── 📄 nginx.conf            # 主配置文件
│
├── 📁 mysql/                    # MySQL配置
│   └── 📁 init/                 # 初始化脚本
│
├── 📄 docker-compose.yml        # Docker Compose配置
├── 📄 deploy.sh                 # 部署脚本
├── 📄 health-check.sh           # 健康检查脚本
├── 📄 env.example               # 环境变量模板
└── 📄 README.md                 # 项目文档
```

## 🚀 快速开始

### 环境要求

- **操作系统**: Ubuntu 20.04+ / CentOS 8+ / Windows 10+
- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **内存**: 最少 4GB
- **磁盘**: 最少 10GB

### 一键部署

```bash
# 1. 克隆项目
git clone <repository-url>
cd TEST_LAB

# 2. 配置环境变量
cp env.example .env
# 编辑 .env 文件，设置您的配置

# 3. 运行部署脚本
chmod +x deploy.sh
./deploy.sh
```

### 手动部署

```bash
# 1. 构建镜像
docker-compose build

# 2. 启动数据库
docker-compose up -d mysql redis

# 3. 等待数据库启动
sleep 30

# 4. 运行迁移
docker-compose run --rm backend python manage.py migrate

# 5. 创建超级用户
docker-compose run --rm backend python manage.py createsuperuser

# 6. 收集静态文件
docker-compose run --rm backend python manage.py collectstatic --noinput

# 7. 启动所有服务
docker-compose up -d
```

### 访问系统

部署完成后，您可以通过以下地址访问系统：

- **系统入口（Nginx）**: http://localhost:${NGINX_PORT:-80}
- **API文档（Swagger）**: http://localhost:${NGINX_PORT:-80}/swagger/
- **管理后台**: http://localhost:${NGINX_PORT:-80}/admin/
- **健康检查**: http://localhost:${NGINX_PORT:-80}/health/
- **Celery监控（Flower）**: http://localhost:${FLOWER_PORT:-5555}

## 🐳 Docker部署

### 服务架构

系统包含以下Docker服务：

| 服务 | 端口 | 描述 |
|------|------|------|
| nginx | ${NGINX_PORT:-80} | 统一入口（反向代理 + 静态资源 + /api 转发） |
| frontend | - | Vue.js 前端（由 nginx 反代访问） |
| backend | 8000 | Django后端API（容器内，通常不直接暴露到公网） |
| mysql | ${DB_PORT:-3307} | MySQL数据库（仅本机映射端口，容器内为 3306） |
| redis | 6379 | Redis缓存 |
| celery_worker | - | Celery工作进程（异步任务处理） |
| celery_beat | - | Celery定时任务调度器 |
| celery_flower | ${FLOWER_PORT:-5555} | Celery任务监控界面 |

### 环境变量配置

#### Docker部署环境变量
创建根目录的 `.env` 文件并配置以下变量（用于Docker Compose部署）：

```bash
# 环境配置
ENVIRONMENT=production
DEBUG=False

# Django配置
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com
CORS_ALLOWED_ORIGINS=http://localhost,https://your-domain.com
CSRF_TRUSTED_ORIGINS=http://localhost,https://your-domain.com

# 数据库配置
DB_ROOT_PASSWORD=your-mysql-root-password
DB_NAME=django_backend
DB_USER=django_user
DB_PASSWORD=django_password
DB_PORT=3306/3307 (如果本地被占用)

# Redis配置
REDIS_PASSWORD=your-redis-password
REDIS_PORT=6379

# 邮件配置
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-password

# Nginx配置
NGINX_PORT=8080
NGINX_SSL_PORT=8443

# Celery Flower配置
FLOWER_PORT=5555

# 域名配置
DOMAIN_NAME=your-domain.com
FRONTEND_URL=https://your-domain.com
```

### 服务器端“拉取镜像直接运行”（docker-compose.cloud.yml）

当你在服务器上使用 `docker-compose.cloud.yml`（从云仓库拉取镜像）启动时，除了拉取镜像本身，还会依赖宿主机上的少量文件/目录（以 **bind mount** 形式挂载进容器）。

#### 依赖的宿主机文件/目录（必须存在）

- **`./docker-compose.cloud.yml`**
  - 用于定义从云仓库拉取的镜像、网络、数据卷、健康检查等。
- **`./.env`**
  - Compose 会读取该文件中的环境变量（如 `SECRET_KEY`、`IMAGE_TAG`、`DOCKER_REGISTRY`、数据库密码、邮件账号等）。
- **`./mysql/init/`**
  - 会挂载到 MySQL 容器 `/docker-entrypoint-initdb.d`。
  - 仅在 **数据库首次初始化（数据卷为空）** 时执行目录下的 `*.sql` / `*.sh`。
- **`./nginx/nginx.conf`**
  - 会挂载到 Nginx 容器 `/etc/nginx/nginx.conf`，作为反向代理与静态资源/接口转发的核心配置。

#### 不依赖宿主机脚本（由 Docker 自动创建/维护）

- `mysql_cloud_data`、`redis_cloud_data`、`backend_cloud_static`、`backend_cloud_media`、`backend_cloud_logs`、`nginx_cloud_logs` 等 **named volumes**
  - 这些数据卷会由 Docker 自动创建与管理，不需要你在宿主机提前创建目录。

#### 可选依赖（按需启用）

- **Docker Registry 登录**：服务器需要能访问镜像仓库，并执行：
  - `docker login <your-registry>`
- **HTTPS 证书目录**：如你在 `nginx/nginx.conf` 中启用了 HTTPS 并需要挂载证书，则还需要在宿主机准备证书目录（例如 `./ssl/`）。

#### 最小启动步骤（服务器）

```bash
# 1) 准备 .env（至少要有 SECRET_KEY、DB_ROOT_PASSWORD/DB_PASSWORD、IMAGE_TAG 等）
cp env.example .env

# 2) 登录镜像仓库（如果仓库是私有的）
docker login crpi-c1xccf2ja35k2iok.cn-wulanchabu.personal.cr.aliyuncs.com

# 3) 拉取并启动
docker compose -f docker-compose.cloud.yml pull
docker compose -f docker-compose.cloud.yml up -d
```

说明：

- `DB_PORT` 是 **本机映射端口**（`docker-compose.yml` 中为 `${DB_PORT}:3306`），容器内 MySQL 仍然是 `3306`。
- 如果本机 80 端口不可用（或需要管理员权限），可以把 `NGINX_PORT` 改成 `8080` 再启动。

#### 单独开发环境变量

**后端开发**：
```bash
# 复制后端环境变量模板
cp backend/.env.example backend/.env
# 编辑 backend/.env 文件，配置数据库、Redis、邮件等
```

**前端开发**：
```bash
# 复制前端环境变量模板
cp frontend/.env.example frontend/.env
# 编辑 frontend/.env 文件，配置API地址等
```

### 常用命令

```bash
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down

# 查看服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f [service_name]

# 重启服务
docker-compose restart [service_name]

# 进入容器
docker-compose exec [service_name] bash

# 健康检查
./health-check.sh
```

## 🔧 开发指南

### 前端开发

```bash
# 进入前端目录
cd frontend

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，设置 VITE_API_BASE_URL=http://localhost:8000/api

# 说明：当前前端默认不再启用 Mock 拦截，所有请求直接走后端。

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 代码检查
npm run lint

# 代码格式化
npm run format
```

### 后端开发

```bash
# 进入后端目录
cd backend

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，配置数据库、Redis、邮件等

# 创建虚拟环境（已在 backend/ 下）
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 载入开发数据（推荐）
python manage.py seed_data

# 创建超级用户
python manage.py createsuperuser

# 运行开发服务器
python manage.py runserver

# 收集静态文件
python manage.py collectstatic
```

### 数据库管理

```bash
# 进入MySQL容器
docker-compose exec mysql mysql -u root -p

# 备份数据库
docker-compose exec mysql mysqldump -u root -p django_backend > backup.sql

# 恢复数据库
docker-compose exec -T mysql mysql -u root -p django_backend < backup.sql
```

### Celery任务管理

```bash
# 查看Celery Worker状态
docker-compose exec celery_worker celery -A main_backend status

# 查看活跃任务
docker-compose exec celery_worker celery -A main_backend active

# 查看任务统计
docker-compose exec celery_worker celery -A main_backend stats

# 重启Celery Worker
docker-compose restart celery_worker

# 重启Celery Beat
docker-compose restart celery_beat

# 查看Celery日志
docker-compose logs -f celery_worker
docker-compose logs -f celery_beat
```

## 📡 API文档

### 认证方式

系统使用Token认证，获取Token后需要在请求头中添加：

```
Authorization: Token <your_token>
```

## 🏫 学院成员批量导入

系统支持在“学院详情”页对该学院批量导入成员（将学生/教师批量绑定到学院）。

### 前端入口

- 学院列表 -> 查看详情 -> 点击 **“批量导入成员”**
- 支持粘贴：换行/逗号/空格分隔的学号/工号

### 后端接口

- `POST /api/colleges/{id}/bulk_assign/`

请求体示例：

```json
{
  "entity_type": "student",
  "identifiers": "20240001\n20240002\n20240003"
}
```

返回示例：

```json
{
  "success": true,
  "entity_type": "student",
  "college_id": "C001",
  "input_count": 3,
  "success_count": 2,
  "missing_count": 1,
  "missing": ["20240003"]
}
```

### 主要API端点

#### 认证相关
- `POST /api/users/login/` - 用户登录
- `POST /api/users/logout/` - 用户登出
- `POST /api/auth/register/` - 学生注册
- `POST /api/auth/send-verification-code/` - 发送验证码

#### 用户管理
- `GET /api/users/` - 获取用户列表
- `POST /api/users/` - 创建用户
- `GET /api/users/{id}/` - 获取用户详情
- `PUT /api/users/{id}/` - 更新用户信息

#### 设备管理
- `GET /api/devices/` - 获取设备列表
- `POST /api/devices/` - 创建设备
- `GET /api/devices/{id}/` - 获取设备详情
- `PUT /api/devices/{id}/` - 更新设备信息

#### 借用管理
- `GET /api/borrow-requests/` - 获取借用申请列表
- `POST /api/borrow-requests/` - 创建借用申请
- `PUT /api/borrow-requests/{id}/approve/` - 批准申请
- `PUT /api/borrow-requests/{id}/reject/` - 拒绝申请

### 在线API文档

部署后可通过以下地址访问完整的API文档：

- **Swagger UI**: http://localhost:${NGINX_PORT:-80}/swagger/
- **ReDoc**: http://localhost:${NGINX_PORT:-80}/redoc/

## 🧪 测试

### 前端测试

```bash
cd frontend
npm run test
```

### 后端测试

```bash
cd backend
python manage.py test
```

### 快速功能测试（推荐）

启动后端服务后运行：

```bash
cd backend
python smoke_test_api.py
```

可选环境变量：

```bash
set BASE_URL=http://127.0.0.1:8000/api
set ADMIN_USERNAME=admin
set ADMIN_PASSWORD=admin123
```

### 集成测试

```bash
# 运行健康检查
./health-check.sh

# 检查服务状态
docker-compose ps
```

## 📊 监控

### 日志查看

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f nginx

# 实时查看日志
docker-compose logs -f --tail=100
```

### 性能监控

```bash
# 查看容器资源使用
docker stats

# 查看服务健康状态
docker-compose ps
```

### 数据库监控

```bash
# 进入MySQL监控
docker-compose exec mysql mysql -u root -p

# 查看数据库状态
SHOW STATUS;
SHOW PROCESSLIST;
```

## 🤝 贡献指南

### 开发流程

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

### 代码规范

- 前端使用 ESLint + Prettier
- 后端遵循 PEP 8 规范
- 提交信息使用约定式提交格式
- 所有代码需要添加适当的注释

### 测试要求

- 新功能需要添加相应的测试用例
- 确保所有测试通过
- 代码覆盖率不低于 80%

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。
---

<div align="center">

**Made with ❤️ by TEST_LAB Team**

[⬆️ 回到顶部](#-test_lab-实验室设备管理系统)

</div>

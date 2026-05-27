# TEST_LAB 系统部署指南

## 🚀 快速部署

### 1. 环境要求

- Docker 20.10+
- Docker Compose 2.0+
- 至少 4GB 内存
- 至少 10GB 磁盘空间

### 2. 部署步骤

```bash
# 1. 克隆项目
git clone <your-repo-url>
cd test_lab

# 2. 配置环境变量
cp env.example .env
# 编辑 .env 文件，设置必要的环境变量

# 3. 运行部署脚本
chmod +x deploy.sh
./deploy.sh
```

### 3. 环境变量配置

编辑 `.env` 文件，设置以下关键变量：

```bash
# 必须配置
SECRET_KEY=your-secret-key-here
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-password

# 可选配置
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com
DB_ROOT_PASSWORD=your-mysql-root-password
REDIS_PASSWORD=your-redis-password
```

## 🐳 Docker 服务架构

### 服务组成

1. **前端 (frontend)**: Vue.js 应用
2. **后端 (backend)**: Django REST API
3. **数据库 (mysql)**: MySQL 8.0
4. **缓存 (redis)**: Redis 7
5. **代理 (nginx)**: Nginx 反向代理
6. **任务队列 (celery_worker)**: Celery 工作进程
7. **定时任务 (celery_beat)**: Celery 定时调度

### 网络架构

```
Internet → Nginx → Frontend (Vue.js)
                → Backend (Django)
                → MySQL
                → Redis
```

## 📁 目录结构

```
.
├── backend/                    # Django 后端（项目根）
│   ├── Dockerfile
│   ├── uwsgi.ini
│   └── requirements.txt
├── frontend/                   # Vue.js 前端
│   ├── Dockerfile
│   └── nginx.conf
├── nginx/                      # Nginx 配置
│   └── nginx.conf
├── mysql/                      # MySQL 初始化
│   └── init/
├── docker-compose.yml          # Docker Compose 配置
├── deploy.sh                   # 部署脚本
├── health-check.sh             # 健康检查脚本
└── env.example                 # 环境变量模板
```

## 🔧 常用命令

### 服务管理

```bash
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down

# 重启特定服务
docker-compose restart backend

# 查看服务状态
docker-compose ps

# 查看服务日志
docker-compose logs -f backend
```

### 数据库操作

```bash
# 运行数据库迁移
docker-compose run --rm backend python manage.py migrate

# 创建超级用户
docker-compose run --rm backend python manage.py createsuperuser

# 进入数据库
docker-compose exec mysql mysql -u root -p
```

### 维护操作

```bash
# 健康检查
./health-check.sh

# 备份数据库
docker-compose exec mysql mysqldump -u root -p django_backend > backup.sql

# 恢复数据库
docker-compose exec -T mysql mysql -u root -p django_backend < backup.sql
```

## 🔒 安全配置

### 生产环境安全设置

1. **环境变量**: 所有敏感信息通过环境变量配置
2. **HTTPS**: 配置SSL证书启用HTTPS
3. **防火墙**: 只开放必要端口
4. **数据库**: 使用强密码，限制访问权限
5. **Redis**: 启用密码认证

### SSL 配置

1. 将SSL证书放入 `ssl/` 目录
2. 修改 `nginx/nginx.conf` 启用HTTPS配置
3. 设置 `SECURE_SSL_REDIRECT=True` 环境变量

## 📊 监控和日志

### 日志位置

- 应用日志: `docker-compose logs -f backend`
- Nginx日志: `docker-compose logs -f nginx`
- 数据库日志: `docker-compose logs -f mysql`

### 性能监控

```bash
# 查看资源使用情况
docker stats

# 查看服务健康状态
docker-compose ps
```

## 🚨 故障排除

### 常见问题

1. **端口冲突**: 修改 `.env` 文件中的端口配置
2. **内存不足**: 增加系统内存或调整Docker资源限制
3. **数据库连接失败**: 检查数据库服务状态和网络连接
4. **静态文件404**: 运行 `collectstatic` 命令

### 日志查看

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs backend

# 实时查看日志
docker-compose logs -f backend
```

## 🔄 更新部署

```bash
# 1. 拉取最新代码
git pull

# 2. 重新构建镜像
docker-compose build

# 3. 重启服务
docker-compose up -d

# 4. 运行数据库迁移（如有）
docker-compose run --rm backend python manage.py migrate
```

## 📞 技术支持

如遇到部署问题，请检查：

1. Docker 和 Docker Compose 版本
2. 系统资源（内存、磁盘空间）
3. 网络连接和防火墙设置
4. 环境变量配置
5. 服务日志信息

# Docker 快速启动指南

## 问题解决

### 1. 依赖冲突问题
已修复 `django-celery-beat` 版本冲突，更新到 2.7.0 以支持 Django 5.x。

### 2. 镜像构建问题
所有服务现在都从本地构建，不再依赖远程仓库。

## 快速启动

### 1. 环境准备
```bash
# 确保有 .env 文件
cp env.example .env
# 编辑 .env 文件，设置必要的环境变量
```

### 2. 启动服务

#### 生产环境（本地构建）
```bash
# 构建并启动
docker-compose up -d --build

# 或者使用 Makefile
make up
```

#### 开发环境
```bash
# 使用开发配置
docker-compose -f docker-compose.dev.yml up -d --build

# 或者使用 Makefile
make dev
```

### 3. 查看服务状态
```bash
# 查看容器状态
docker-compose ps

# 查看日志
docker-compose logs -f

# 健康检查
curl http://localhost:8000/health/
curl http://localhost/health
```

## 配置文件说明

### docker-compose.yml
- **生产环境配置**
- 所有服务从本地构建
- 使用 uwsgi 运行 Django
- 包含完整的服务栈

### docker-compose.dev.yml
- **开发环境配置**
- 源代码挂载，支持热重载
- 使用 Django 开发服务器
- 简化的服务配置

### docker-compose.cloud.yml
- **云仓库配置**
- 从远程仓库拉取镜像
- 需要先构建并推送镜像

## 常用命令

### 使用 Makefile
```bash
# 启动生产环境
make up

# 启动开发环境
make dev

# 查看日志
make logs

# 停止服务
make down

# 重启服务
make restart

# 健康检查
make health
```

### 直接使用 Docker Compose
```bash
# 生产环境
docker-compose up -d --build
docker-compose down
docker-compose logs -f

# 开发环境
docker-compose -f docker-compose.dev.yml up -d --build
docker-compose -f docker-compose.dev.yml down
docker-compose -f docker-compose.dev.yml logs -f
```

## 服务端口

- **前端**: http://localhost (端口 80)
- **后端 API**: http://localhost:8000
- **Nginx 代理**: http://localhost:8080
- **Celery Flower**: http://localhost:5555
- **MySQL**: localhost:3306
- **Redis**: localhost:6379

## 故障排除

### 1. 构建失败
```bash
# 清理并重新构建
docker-compose down -v
docker system prune -f
docker-compose up -d --build
```

### 2. 端口冲突
检查 `.env` 文件中的端口配置，确保没有冲突。

### 3. 数据库连接问题
```bash
# 检查数据库容器
docker-compose logs mysql

# 进入数据库容器
docker-compose exec mysql mysql -u root -p
```

### 4. 权限问题
```bash
# 检查文件权限
ls -la backend/
ls -la frontend/

# 修复权限
chmod +x backend/manage.py
```

## 环境变量

主要环境变量（在 `.env` 文件中配置）：

```bash
# 数据库配置
DB_ROOT_PASSWORD=your-secure-password
DB_PASSWORD=your-secure-password

# Django 配置
SECRET_KEY=your-secret-key
DEBUG=False

# Redis 配置
REDIS_PASSWORD=your-redis-password

# 邮件配置（可选）
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-password
```

## 下一步

1. 配置 `.env` 文件
2. 运行 `docker-compose up -d --build`
3. 访问 http://localhost 查看应用
4. 查看日志确认服务正常运行

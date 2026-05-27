# 🐧 Ubuntu 系统 Docker 部署指南

## 📋 目录

- [🎯 概述](#-概述)
- [🔧 环境准备](#-环境准备)
- [📦 安装Docker](#-安装docker)
- [🚀 部署系统](#-部署系统)
- [🔧 系统配置](#-系统配置)
- [📊 监控管理](#-监控管理)
- [🛠️ 故障排除](#️-故障排除)
- [🔒 安全配置](#-安全配置)

## 🎯 概述

本指南详细说明如何在Ubuntu系统上部署TEST_LAB实验室设备管理系统。系统采用Docker容器化部署，包含前端、后端、数据库、缓存和任务队列等8个服务。

### 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Ubuntu 服务器  │    │   Docker 容器   │    │   外部访问      │
│                 │    │                 │    │                 │
│ • Docker 20.10+ │    │ • Nginx (8080)  │    │ • 浏览器        │
│ • Docker Compose│    │ • Frontend (80) │    │ • API客户端     │
│ • 4GB+ 内存     │    │ • Backend (8000)│    │ • 移动端        │
│ • 10GB+ 磁盘    │    │ • MySQL (3306)  │    │                 │
│                 │    │ • Redis (6379)  │    │                 │
│                 │    │ • Celery Worker │    │                 │
│                 │    │ • Celery Beat   │    │                 │
│                 │    │ • Celery Flower │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🔧 环境准备

### 系统要求

- **操作系统**: Ubuntu 20.04 LTS 或更高版本
- **内存**: 最少 4GB，推荐 8GB
- **磁盘**: 最少 20GB 可用空间
- **网络**: 稳定的互联网连接
- **权限**: sudo 权限

### 检查系统信息

```bash
# 检查Ubuntu版本
lsb_release -a

# 检查内存
free -h

# 检查磁盘空间
df -h

# 检查网络连接
ping -c 3 google.com
```

## 📦 安装Docker

### 1. 更新系统包

```bash
# 更新包索引
sudo apt update

# 升级系统包
sudo apt upgrade -y

# 安装必要的包
sudo apt install -y \
    apt-transport-https \
    ca-certificates \
    curl \
    gnupg \
    lsb-release \
    software-properties-common
```

### 2. 安装Docker

```bash
# 添加Docker官方GPG密钥
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# 添加Docker仓库
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 更新包索引
sudo apt update

# 安装Docker
sudo apt install -y docker-ce docker-ce-cli containerd.io

# 启动Docker服务
sudo systemctl start docker
sudo systemctl enable docker

# 验证安装
sudo docker --version
```

### 3. 安装Docker Compose

```bash
# 下载Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose

# 添加执行权限
sudo chmod +x /usr/local/bin/docker-compose

# 创建软链接
sudo ln -s /usr/local/bin/docker-compose /usr/bin/docker-compose

# 验证安装
docker-compose --version
```

### 4. 配置Docker用户组

```bash
# 将当前用户添加到docker组
sudo usermod -aG docker $USER

# 重新登录或执行以下命令使组权限生效
newgrp docker

# 验证权限
docker ps
```

## 🚀 部署系统

### 1. 获取项目代码

```bash
# 克隆项目（替换为您的仓库地址）
git clone <your-repository-url>
cd TEST_LAB

# 或者下载并解压项目文件
# wget <project-zip-url>
# unzip TEST_LAB.zip
# cd TEST_LAB
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp env.example .env

# 编辑环境变量文件
nano .env
```

**重要配置项**：

```bash
# 环境配置
ENVIRONMENT=production
DEBUG=False

# Django配置 - 必须修改
SECRET_KEY=your-very-secure-secret-key-here-please-change-this
ALLOWED_HOSTS=localhost,127.0.0.1,your-server-ip,your-domain.com
CORS_ALLOWED_ORIGINS=http://localhost,https://your-domain.com
CSRF_TRUSTED_ORIGINS=http://localhost,https://your-domain.com

# 数据库配置 - 建议修改
DB_ROOT_PASSWORD=your-secure-mysql-root-password
DB_NAME=django_backend
DB_USER=django_user
DB_PASSWORD=your-secure-django-db-password

# Redis配置 - 建议修改
REDIS_PASSWORD=your-secure-redis-password

# 邮件配置 - 必须配置
EMAIL_HOST_USER=your-email@example.com
EMAIL_HOST_PASSWORD=your-email-app-password

# 服务器配置
NGINX_PORT=8080
FLOWER_PORT=5555
DOMAIN_NAME=your-domain.com
FRONTEND_URL=https://your-domain.com
```

### 3. 创建必要的目录

```bash
# 创建日志和配置目录
sudo mkdir -p /var/log/django
sudo mkdir -p /var/log/uwsgi
sudo mkdir -p /var/run/uwsgi
sudo mkdir -p /var/log/nginx

# 设置权限
sudo chown -R $USER:$USER /var/log/django
sudo chown -R $USER:$USER /var/log/uwsgi
sudo chown -R $USER:$USER /var/run/uwsgi
```

### 4. 部署系统

```bash
# 给部署脚本添加执行权限
chmod +x deploy.sh
chmod +x health-check.sh

# 运行部署脚本
./deploy.sh
```

**手动部署步骤**：

```bash
# 1. 构建Docker镜像
docker-compose build

# 2. 启动数据库服务
docker-compose up -d mysql redis

# 3. 等待数据库启动（约30秒）
sleep 30

# 4. 检查数据库连接
docker-compose exec mysql mysqladmin ping -h localhost

# 5. 运行数据库迁移
docker-compose run --rm backend python manage.py migrate

# 6. 创建超级用户
docker-compose run --rm backend python manage.py createsuperuser

# 7. 收集静态文件
docker-compose run --rm backend python manage.py collectstatic --noinput

# 8. 启动所有服务
docker-compose up -d

# 9. 检查服务状态
docker-compose ps
```

### 5. 验证部署

```bash
# 运行健康检查
./health-check.sh

# 检查服务状态
docker-compose ps

# 查看服务日志
docker-compose logs --tail=50
```

## 🔧 系统配置

### 防火墙配置

```bash
# 安装UFW防火墙
sudo apt install -y ufw

# 配置防火墙规则
sudo ufw default deny incoming
sudo ufw default allow outgoing

# 允许SSH
sudo ufw allow ssh

# 允许HTTP和HTTPS
sudo ufw allow 80
sudo ufw allow 443

# 允许应用端口
sudo ufw allow 8080  # Nginx
sudo ufw allow 5555  # Celery Flower

# 启用防火墙
sudo ufw enable

# 查看防火墙状态
sudo ufw status
```

### 系统优化

```bash
# 优化系统参数
sudo tee -a /etc/sysctl.conf << EOF
# 网络优化
net.core.rmem_max = 16777216
net.core.wmem_max = 16777216
net.ipv4.tcp_rmem = 4096 87380 16777216
net.ipv4.tcp_wmem = 4096 65536 16777216
net.ipv4.tcp_congestion_control = bbr

# 文件描述符限制
fs.file-max = 2097152
EOF

# 应用配置
sudo sysctl -p

# 设置文件描述符限制
sudo tee -a /etc/security/limits.conf << EOF
* soft nofile 65536
* hard nofile 65536
* soft nproc 32768
* hard nproc 32768
EOF
```

### 自动启动配置

```bash
# 创建系统服务文件
sudo tee /etc/systemd/system/test-lab.service << EOF
[Unit]
Description=TEST_LAB System
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/path/to/TEST_LAB
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# 替换路径为实际项目路径
sudo sed -i 's|/path/to/TEST_LAB|'$(pwd)'|g' /etc/systemd/system/test-lab.service

# 启用服务
sudo systemctl enable test-lab.service

# 启动服务
sudo systemctl start test-lab.service

# 检查服务状态
sudo systemctl status test-lab.service
```

## 📊 监控管理

### 服务监控

```bash
# 查看所有服务状态
docker-compose ps

# 查看服务资源使用
docker stats

# 查看服务日志
docker-compose logs -f [service_name]

# 实时查看所有日志
docker-compose logs -f --tail=100
```

### 数据库监控

```bash
# 进入MySQL容器
docker-compose exec mysql mysql -u root -p

# 查看数据库状态
SHOW STATUS;
SHOW PROCESSLIST;
SHOW VARIABLES LIKE 'max_connections';

# 查看数据库大小
SELECT 
    table_schema AS 'Database',
    ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) AS 'Size (MB)'
FROM information_schema.tables 
GROUP BY table_schema;
```

### Celery监控

```bash
# 访问Celery Flower监控界面
# http://your-server-ip:5555

# 查看Celery Worker状态
docker-compose exec celery_worker celery -A main_backend status

# 查看活跃任务
docker-compose exec celery_worker celery -A main_backend active

# 查看任务统计
docker-compose exec celery_worker celery -A main_backend stats

# 查看定时任务
docker-compose exec celery_beat celery -A main_backend beat --loglevel=info
```

### 日志管理

```bash
# 查看系统日志
sudo journalctl -u docker -f

# 查看应用日志
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f nginx

# 日志轮转配置
sudo tee /etc/logrotate.d/docker-containers << EOF
/var/lib/docker/containers/*/*.log {
    rotate 7
    daily
    compress
    size=1M
    missingok
    delaycompress
    copytruncate
}
EOF
```

## 🛠️ 故障排除

### 常见问题

#### 1. 端口冲突

```bash
# 检查端口占用
sudo netstat -tlnp | grep :8080
sudo lsof -i :8080

# 修改端口配置
nano .env
# 修改 NGINX_PORT=8081
```

#### 2. 内存不足

```bash
# 检查内存使用
free -h
docker stats

# 优化内存使用
# 减少Celery Worker并发数
# 在docker-compose.yml中修改 --concurrency=2
```

#### 3. 磁盘空间不足

```bash
# 检查磁盘使用
df -h
docker system df

# 清理Docker资源
docker system prune -a
docker volume prune
```

#### 4. 数据库连接失败

```bash
# 检查数据库状态
docker-compose exec mysql mysqladmin ping -h localhost

# 查看数据库日志
docker-compose logs mysql

# 重启数据库
docker-compose restart mysql
```

#### 5. Celery任务不执行

```bash
# 检查Redis连接
docker-compose exec redis redis-cli ping

# 检查Celery Worker状态
docker-compose exec celery_worker celery -A main_backend status

# 重启Celery服务
docker-compose restart celery_worker celery_beat
```

### 性能优化

#### 1. 数据库优化

```bash
# 进入MySQL容器
docker-compose exec mysql mysql -u root -p

# 优化MySQL配置
# 在MySQL配置文件中添加：
[mysqld]
innodb_buffer_pool_size = 1G
innodb_log_file_size = 256M
max_connections = 200
query_cache_size = 64M
```

#### 2. Redis优化

```bash
# 进入Redis容器
docker-compose exec redis redis-cli

# 查看Redis配置
CONFIG GET "*"

# 优化内存使用
CONFIG SET maxmemory 512mb
CONFIG SET maxmemory-policy allkeys-lru
```

#### 3. Nginx优化

```bash
# 编辑Nginx配置
nano nginx/nginx.conf

# 优化配置项：
worker_processes auto;
worker_connections 1024;
keepalive_timeout 65;
gzip on;
gzip_comp_level 6;
```

## 🔒 安全配置

### SSL证书配置

```bash
# 创建SSL证书目录
sudo mkdir -p ssl

# 使用Let's Encrypt获取免费SSL证书
sudo apt install -y certbot

# 获取证书（替换为您的域名）
sudo certbot certonly --standalone -d your-domain.com

# 复制证书到项目目录
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/

# 设置权限
sudo chown -R $USER:$USER ssl/
```

### 安全加固

```bash
# 1. 禁用root登录
sudo sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config

# 2. 更改SSH端口
sudo sed -i 's/#Port 22/Port 2222/' /etc/ssh/sshd_config

# 3. 配置fail2ban
sudo apt install -y fail2ban
sudo systemctl enable fail2ban
sudo systemctl start fail2ban

# 4. 自动安全更新
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

### 备份策略

```bash
# 创建备份脚本
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/backup/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR

# 备份数据库
docker-compose exec -T mysql mysqldump -u root -p$DB_ROOT_PASSWORD django_backend > $BACKUP_DIR/database.sql

# 备份媒体文件
docker-compose exec backend tar -czf - /app/media > $BACKUP_DIR/media.tar.gz

# 备份配置文件
cp .env $BACKUP_DIR/
cp docker-compose.yml $BACKUP_DIR/

echo "Backup completed: $BACKUP_DIR"
EOF

chmod +x backup.sh

# 设置定时备份（每天凌晨2点）
(crontab -l 2>/dev/null; echo "0 2 * * * /path/to/backup.sh") | crontab -
```

## 📞 技术支持

### 获取帮助

- 📧 **邮箱支持**: admin@testlab.com
- 📖 **文档**: [README.md](README.md)
- 🐛 **问题反馈**: [GitHub Issues](https://github.com/your-repo/issues)

### 常用命令速查

```bash
# 服务管理
docker-compose up -d          # 启动所有服务
docker-compose down           # 停止所有服务
docker-compose restart [service] # 重启服务
docker-compose ps             # 查看服务状态
docker-compose logs -f [service] # 查看日志

# 数据库管理
docker-compose exec mysql mysql -u root -p  # 进入数据库
docker-compose exec mysql mysqldump -u root -p django_backend > backup.sql  # 备份

# Celery管理
docker-compose exec celery_worker celery -A main_backend status  # 查看状态
docker-compose restart celery_worker celery_beat  # 重启Celery

# 系统监控
docker stats                  # 查看资源使用
./health-check.sh            # 健康检查
```

---

**🎉 恭喜！您已成功在Ubuntu系统上部署了TEST_LAB实验室设备管理系统！**

现在您可以通过 http://your-server-ip:8080 访问系统了。

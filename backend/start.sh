#!/bin/bash

# 创建必要的日志目录
mkdir -p /app/logs/uwsgi
mkdir -p /var/log/uwsgi

# 等待数据库就绪
echo "等待数据库连接..."
python -c "
import time
import os
import django
from django.conf import settings

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'main_backend.settings')
django.setup()

from django.db import connection
from django.db.utils import OperationalError

max_retries = 30
retry_count = 0

while retry_count < max_retries:
    try:
        connection.ensure_connection()
        print('数据库连接成功!')
        break
    except OperationalError:
        retry_count += 1
        print(f'数据库连接失败，重试 {retry_count}/{max_retries}...')
        time.sleep(2)
else:
    print('数据库连接超时，退出')
    exit(1)
"

# 执行数据库迁移
echo "执行数据库迁移..."
python manage.py migrate --noinput

# 收集静态文件
echo "收集静态文件..."
python manage.py collectstatic --noinput

# 创建超级用户（如果不存在）
# 注意：如果存在 init_data.py，则由 init_data.py 统一负责创建/修正 admin 账号，避免重复创建导致唯一键冲突
if [ -f "/app/init_data.py" ]; then
    echo "检测到 init_data.py，跳过默认超级用户创建（由 init_data.py 统一处理）"
else
    echo "检查超级用户..."
    python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print('创建默认超级用户: admin/admin123')
else:
    print('超级用户已存在')
"
fi

# 运行数据初始化脚本（如果存在）
if [ -f "/app/init_data.py" ]; then
    echo "运行数据初始化脚本..."
    python /app/init_data.py
else
    echo "数据初始化脚本不存在，跳过"
fi

# 启动 ASGI (uvicorn)
echo "启动 ASGI 服务器 (uvicorn)..."
exec uvicorn main_backend.asgi:application --host 0.0.0.0 --port 8000 --proxy-headers


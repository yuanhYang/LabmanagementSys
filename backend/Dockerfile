# 使用Python 3.12作为基础镜像
FROM python:3.12-slim

# 设置构建参数
ARG BUILD_ENV=production

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# 设置工作目录
WORKDIR /app

# 安装系统依赖（优化：使用更轻量的包和缓存清理）
RUN set -eux; \
    apt-get -o Acquire::Retries=5 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 update; \
    apt-get -o Acquire::Retries=5 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30 install -y \
    --no-install-recommends \
    --fix-missing \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    curl \
    gettext; \
    rm -rf /var/lib/apt/lists/*; \
    apt-get clean

# 创建非root用户
RUN groupadd -r django && useradd -r -g django django

# 复制requirements文件（利用Docker缓存）
COPY requirements.txt .

# 安装Python依赖（使用更快的pip配置）
RUN python - <<'PY'
import pathlib
from codecs import BOM_UTF8

p = pathlib.Path("requirements.txt")
b = p.read_bytes()

# Some Windows editors save as UTF-16 (NUL bytes). Pip then sees "\x00a\x00s..."
if b"\x00" in b[:200]:
    s = b.decode("utf-16")
    p.write_bytes(s.encode("utf-8"))
else:
    # Drop UTF-8 BOM if present
    if b.startswith(BOM_UTF8):
        p.write_bytes(b[len(BOM_UTF8):])
PY

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# 复制项目文件
COPY . .

# 创建必要的目录并设置权限
RUN mkdir -p /var/log/django /app/staticfiles /app/media /app/logs /app/static \
    && chown -R django:django /app /var/log/django

# 设置权限
RUN chmod +x /app/manage.py
RUN chmod +x /app/start.sh

# 根据构建环境决定是否收集静态文件
# 跳过 collectstatic 在构建时执行，改为在容器启动时执行
# RUN if [ "$BUILD_ENV" = "production" ]; then \
#         python manage.py collectstatic --noinput; \
#     fi

# 切换到非root用户
USER django

# 暴露端口
EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health/ || exit 1

# 启动命令
CMD ["./start.sh"]

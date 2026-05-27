# ====================
# Docker Compose 管理脚本
# ====================

# 默认环境
ENV ?= production

# 颜色定义
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

# 帮助信息
.PHONY: help
help:
	@echo "$(BLUE)Docker Compose 管理脚本$(NC)"
	@echo ""
	@echo "$(YELLOW)使用方法:$(NC)"
	@echo "  make [target] [ENV=environment]"
	@echo ""
	@echo "$(YELLOW)可用环境:$(NC)"
	@echo "  production  - 生产环境 (默认)"
	@echo "  development - 开发环境"
	@echo "  cloud       - 云仓库环境"
	@echo ""
	@echo "$(YELLOW)可用命令:$(NC)"
	@echo "  help        - 显示帮助信息"
	@echo "  build       - 构建镜像"
	@echo "  up          - 启动服务"
	@echo "  down        - 停止服务"
	@echo "  restart     - 重启服务"
	@echo "  logs        - 查看日志"
	@echo "  shell       - 进入后端容器"
	@echo "  db-shell    - 进入数据库容器"
	@echo "  clean       - 清理容器和镜像"
	@echo "  backup-db   - 备份数据库"
	@echo "  restore-db  - 恢复数据库"
	@echo "  status      - 查看服务状态"
	@echo "  health      - 健康检查"

# 设置compose文件
ifeq ($(ENV),development)
	COMPOSE_FILE := docker-compose.dev.yml
	COMPOSE_PROJECT := test_lab_dev
else ifeq ($(ENV),cloud)
	COMPOSE_FILE := docker-compose.cloud.yml
	COMPOSE_PROJECT := test_lab_cloud
else
	COMPOSE_FILE := docker-compose.yml
	COMPOSE_PROJECT := test_lab
endif

# 构建镜像
.PHONY: build
build:
	@echo "$(BLUE)构建 $(ENV) 环境镜像...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) build --no-cache

# 启动服务
.PHONY: up
up:
	@echo "$(BLUE)启动 $(ENV) 环境服务...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) up -d

# 停止服务
.PHONY: down
down:
	@echo "$(YELLOW)停止 $(ENV) 环境服务...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) down

# 重启服务
.PHONY: restart
restart: down up

# 查看日志
.PHONY: logs
logs:
	@echo "$(BLUE)查看 $(ENV) 环境日志...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) logs -f

# 查看特定服务日志
.PHONY: logs-backend
logs-backend:
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) logs -f backend

.PHONY: logs-frontend
logs-frontend:
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) logs -f frontend

.PHONY: logs-mysql
logs-mysql:
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) logs -f mysql

# 进入后端容器
.PHONY: shell
shell:
	@echo "$(BLUE)进入后端容器...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) exec backend bash

# 进入数据库容器
.PHONY: db-shell
db-shell:
	@echo "$(BLUE)进入数据库容器...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) exec mysql mysql -u root -p

# 清理容器和镜像
.PHONY: clean
clean:
	@echo "$(RED)清理 $(ENV) 环境...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) down -v --rmi all --remove-orphans

# 备份数据库
.PHONY: backup-db
backup-db:
	@echo "$(BLUE)备份数据库...$(NC)"
	@mkdir -p ./backups
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) exec mysql mysqldump -u root -p$(shell grep DB_ROOT_PASSWORD .env | cut -d '=' -f2) --all-databases > ./backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)数据库备份完成: ./backups/backup_$(shell date +%Y%m%d_%H%M%S).sql$(NC)"

# 恢复数据库
.PHONY: restore-db
restore-db:
	@echo "$(YELLOW)恢复数据库...$(NC)"
	@read -p "请输入备份文件路径: " file; \
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) exec -T mysql mysql -u root -p$(shell grep DB_ROOT_PASSWORD .env | cut -d '=' -f2) < $$file
	@echo "$(GREEN)数据库恢复完成$(NC)"

# 查看服务状态
.PHONY: status
status:
	@echo "$(BLUE)$(ENV) 环境服务状态:$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) ps

# 健康检查
.PHONY: health
health:
	@echo "$(BLUE)健康检查...$(NC)"
	@echo "$(YELLOW)后端服务:$(NC)"
	@curl -f http://localhost:8000/health/ && echo "$(GREEN)✓ 后端服务正常$(NC)" || echo "$(RED)✗ 后端服务异常$(NC)"
	@echo "$(YELLOW)前端服务:$(NC)"
	@curl -f http://localhost/health && echo "$(GREEN)✓ 前端服务正常$(NC)" || echo "$(RED)✗ 前端服务异常$(NC)"
	@echo "$(YELLOW)Nginx代理:$(NC)"
	@curl -f http://localhost:8080/health/ && echo "$(GREEN)✓ Nginx代理正常$(NC)" || echo "$(RED)✗ Nginx代理异常$(NC)"

# 初始化项目
.PHONY: init
init:
	@echo "$(BLUE)初始化项目...$(NC)"
	@if [ ! -f .env ]; then \
		echo "$(YELLOW)复制环境配置文件...$(NC)"; \
		cp env.example .env; \
		echo "$(GREEN)请编辑 .env 文件配置环境变量$(NC)"; \
	fi
	@mkdir -p ./data/mysql ./logs/backend ./logs/nginx ./backups
	@echo "$(GREEN)项目初始化完成$(NC)"

# 开发环境快捷命令
.PHONY: dev
dev:
	@echo "$(BLUE)启动开发环境...$(NC)"
	$(MAKE) up ENV=development

.PHONY: dev-logs
dev-logs:
	$(MAKE) logs ENV=development

.PHONY: dev-shell
dev-shell:
	$(MAKE) shell ENV=development

# 生产环境快捷命令
.PHONY: prod
prod:
	@echo "$(BLUE)启动生产环境...$(NC)"
	$(MAKE) up ENV=production

.PHONY: prod-logs
prod-logs:
	$(MAKE) logs ENV=production

# 更新服务
.PHONY: update
update:
	@echo "$(BLUE)更新服务...$(NC)"
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) pull
	docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) up -d

# 查看资源使用情况
.PHONY: stats
stats:
	@echo "$(BLUE)容器资源使用情况:$(NC)"
	docker stats $(shell docker-compose -f $(COMPOSE_FILE) -p $(COMPOSE_PROJECT) ps -q)

# 云仓库相关命令
.PHONY: build-images
build-images:
	@echo "$(BLUE)构建镜像...$(NC)"
	./build-and-push.sh build

.PHONY: push-images
push-images:
	@echo "$(BLUE)推送镜像...$(NC)"
	./build-and-push.sh push

.PHONY: build-push-images
build-push-images:
	@echo "$(BLUE)构建并推送镜像...$(NC)"
	./build-and-push.sh build-push

.PHONY: cloud
cloud:
	@echo "$(BLUE)启动云仓库环境...$(NC)"
	$(MAKE) up ENV=cloud

.PHONY: cloud-logs
cloud-logs:
	$(MAKE) logs ENV=cloud

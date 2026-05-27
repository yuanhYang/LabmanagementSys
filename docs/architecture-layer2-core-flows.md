# 架构理解体系第二层：核心业务流程

本文档是项目“理解体系”的第二层，聚焦三件事：

- 关键业务流程的文字时序图
- 每条流程对应的代码文件索引
- 需求变更时的影响面导航（先看哪里、一起改哪里）

---

## 1）系统入口与请求拓扑

高层运行路径：

1. 浏览器发起请求
2. Nginx 进行路由分发
3. 前端静态资源直接返回，或 `/api` 代理到 Django
4. Django（DRF）完成鉴权、权限、参数校验
5. 业务逻辑更新模型并触发副作用（消息/邮件/缓存/任务）
6. JSON 响应返回前端

关键文件：

- `nginx/nginx.conf`
- `frontend/src/main.ts`
- `frontend/src/router/index.ts`
- `frontend/src/api/index.ts`
- `backend/main_backend/urls.py`
- `backend/main_backend/settings.py`

---

## 2）登录流程（认证 + Token）

文字时序：

1. 用户在登录页提交账号密码
2. 前端请求 `POST /api/users/login/`
3. 后端序列化器校验凭证
4. 后端登录辅助模块签发/返回 token 与 user 信息
5. 前端将 token 写入本地存储
6. 后续 API 请求自动注入 `Authorization: Token <token>`
7. token 失效时，拦截器清理登录态并跳转登录页

关键文件：

- 前端
  - `frontend/src/views/Login.vue`
  - `frontend/src/api/auth.ts`
  - `frontend/src/api/index.ts`
  - `frontend/src/utils/auth.ts`
- 后端
  - `backend/user_management/urls.py`
  - `backend/user_management/views.py`（登录 action）
  - `backend/user_management/serializers.py`（登录序列化器）
  - `backend/user_management/auth_helpers.py`

变更影响提示：

- 登录请求/响应字段调整时：前后端类型与序列化器要同步改。
- 认证方案切换（如 Token -> JWT）时：拦截器、存储工具、路由守卫必须联动修改。

---

## 3）设备管理流程（CRUD）

文字时序：

1. 设备页面加载并拉取设备列表
2. 用户筛选/搜索（通过 query 参数）
3. 用户在弹窗中新增/编辑/删除设备
4. 后端校验字段及关联关系（如实验室归属）
5. 后端持久化并返回最新实体
6. 前端刷新列表并更新展示状态

关键文件：

- 前端
  - `frontend/src/components/DeviceList.vue`
  - `frontend/src/components/DeviceDialog.vue`
  - `frontend/src/components/DeviceDetailDialog.vue`
  - `frontend/src/api/devices.ts`
- 后端
  - `backend/user_management/models.py`（`Device`）
  - `backend/user_management/serializers.py`（设备序列化器）
  - `backend/user_management/views.py`（`DeviceViewSet`）
  - `backend/user_management/urls.py`

变更影响提示：

- 新增设备状态枚举时，需同步后端 choices/校验与前端状态标签、筛选项。

---

## 4）借用申请流程（学生发起）

文字时序：

1. 学生打开借用申请弹窗并提交表单
2. 前端调用借用申请创建接口
3. 后端校验：
   - 操作人角色是否合法
   - 设备时间窗是否可借
   - 业务约束（时间冲突、重复待审批等）
4. 后端创建 `pending` 状态申请
5. 触发可选副作用（站内消息/通知）
6. 前端在列表与详情中展示最新申请状态

关键文件：

- 前端
  - `frontend/src/components/BorrowRequestDialog.vue`
  - `frontend/src/components/BorrowRequestManagement.vue`
  - `frontend/src/api/borrowRequests.ts`
- 后端
  - `backend/user_management/models.py`（`BorrowRequest`）
  - `backend/user_management/serializers.py`
  - `backend/user_management/views.py`（`BorrowRequestViewSet.create/perform_create`）

变更影响提示：

- 申请状态机有任何改动，都要联测审批流程和归还流程。

---

## 5）审批流程（教师/管理员通过或驳回）

文字时序：

1. 教师/管理员查看待审批列表
2. 前端发起 approve/reject 动作请求
3. 后端进入事务与并发控制策略（如已有锁）
4. 通过时：
   - 申请状态改为 approved
   - 创建借用记录
   - 设备状态改为借出/占用
   - 可自动驳回冲突的待审批申请
5. 驳回时：
   - 申请状态改为 rejected
6. 发送消息通知等副作用
7. 前端刷新审批管理与历史页面

关键文件：

- 前端
  - `frontend/src/components/BorrowRequestManagement.vue`
  - `frontend/src/api/borrowRequests.ts`
- 后端
  - `backend/user_management/views.py`
    - `BorrowRequestViewSet.approve`
    - `BorrowRequestViewSet.reject`
  - `backend/user_management/models.py`
    - `BorrowRequest`
    - `BorrowRecord`
    - `Device`

变更影响提示：

- 审批逻辑是跨实体联动，必须同时校验申请、借用记录、设备三者一致性。

---

## 6）归还流程（借用生命周期结束）

文字时序：

1. 从申请侧或借用记录侧触发归还
2. 后端校验归还权限与当前状态
3. 更新借用记录归还字段
4. 更新申请状态为 returned/closed 路径
5. 更新设备状态为可用（或按规则进入维护）
6. 前端刷新库存与历史视图

关键文件：

- 前端
  - `frontend/src/components/BorrowRecordList.vue`
  - `frontend/src/components/BorrowRequestManagement.vue`
  - `frontend/src/api/borrow.ts`
  - `frontend/src/api/borrowRequests.ts`
- 后端
  - `backend/user_management/views.py`
    - `BorrowRecordViewSet.return_device`
    - `BorrowRequestViewSet.return_device`
  - `backend/user_management/models.py`

变更影响提示：

- 归还有多入口，需重点验证幂等与重复点击行为。

---

## 7）续借流程（延长借用期限）

文字时序：

1. 借用方提交续借申请（新的计划归还时间）
2. 审批方执行通过/驳回
3. 通过后更新借用记录的计划归还时间
4. 历史与状态页面刷新

关键文件：

- 前端
  - 续借相关组件（借用管理模块下）
  - `frontend/src/api/borrow.ts`（或续借专用 API 封装）
- 后端
  - `backend/user_management/views.py`（`BorrowExtensionRequestViewSet`）
  - `backend/user_management/models.py`（`BorrowExtensionRequest`）

---

## 8）消息与通知副作用流程

文字时序：

1. 业务状态迁移发生（审批/驳回/归还/续借等）
2. 后端写入站内消息记录
3. 可选触发邮件或异步任务
4. 前端消息中心拉取未读/已读状态

关键文件：

- 前端
  - `frontend/src/api/messages.ts`
  - `frontend/src/api/notifications.ts`
- 后端
  - `backend/user_management/views.py`（各流程副作用）
  - `backend/user_management/models.py`（消息相关模型）
  - Django settings 与 compose 中的 Celery 相关配置

---

## 9）Agent 流程（当前实现 vs 目标形态）

当前实现路径（已存在）：

1. ChatBox 发起 `POST /api/agent/chat/stream/`
2. 后端鉴权并启动 SSE 流
3. 后端输出 `token` 增量事件及可选 `tool_result`
4. 以 `done` 或 `error` 结束

关键文件：

- 前端
  - `frontend/src/components/ChatBox.vue`
- 后端
  - `backend/agent/urls.py`
  - `backend/agent/views.py`
  - `backend/agent/renderers.py`
  - `backend/agent/tools/user_status.py`

蓝图目标（尚未完整落地）：

- 通用 function-calling 编排循环
- 会话持久化（conversation/message/tool_call 日志）
- 写操作二次确认门控
- 写工具幂等键
- 权限、脱敏、审计策略层

参考文档：

- `Agent蓝图.md`

---

## 10）基础设施与部署流程

文字时序：

1. Docker Compose 构建或拉取镜像
2. MySQL/Redis 先启动
3. Backend 启动并执行迁移/静态资源/初始化
4. Frontend 容器通过 Nginx 提供静态资源
5. 网关 Nginx 将 `/api/` 代理到后端，将 `/` 转到前端
6. Celery worker/beat/flower 运行异步任务与监控

关键文件：

- `docker-compose.yml`
- `docker-compose.cloud.yml`
- `backend/Dockerfile`
- `backend/start.sh`
- `frontend/Dockerfile`
- `frontend/nginx.conf`
- `nginx/nginx.conf`
- `scripts/rebuild_backend.bat`
- `scripts/rebuild_frontend.bat`
- `scripts/push_images.bat`
- `scripts/push_images.sh`

---

## 11）高频改动的快速定位图

- 修改登录/鉴权：
  - `frontend/src/api/index.ts`
  - `frontend/src/utils/auth.ts`
  - `backend/user_management/views.py`
  - `backend/user_management/serializers.py`

- 修改借用生命周期：
  - `backend/user_management/views.py`
  - `backend/user_management/models.py`
  - `frontend/src/components/BorrowRequestManagement.vue`
  - `frontend/src/components/BorrowRecordList.vue`

- 修改权限与安全策略：
  - `backend/main_backend/settings.py`
  - `user_management/views.py` 中权限类与访问限制
  - CORS/CSRF 与认证中间件配置

- 修改部署行为：
  - `docker-compose.yml`
  - `nginx/nginx.conf`
  - 各服务 Dockerfile

- 修改 Agent 行为：
  - `backend/agent/*`
  - `frontend/src/components/ChatBox.vue`
  - `Agent蓝图.md`（设计基线）

---

## 12）建议阅读顺序（实战）

1. `backend/user_management/views.py`
2. `backend/user_management/models.py`
3. `backend/user_management/serializers.py`
4. `backend/main_backend/settings.py`
5. `docker-compose.yml` + `nginx/nginx.conf`
6. `frontend/src/views/DeviceManagement.vue` + `frontend/src/components/*`
7. `frontend/src/api/index.ts` + `frontend/src/api/*.ts`
8. `backend/agent/*` + `Agent蓝图.md`

按这个顺序读，最容易建立“业务 -> 接口 -> 运行时”的稳定认知，减少改功能时的遗漏。

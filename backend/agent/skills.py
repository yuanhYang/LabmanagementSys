from typing import List, Set


def _priority_role(role_tags: Set[str]) -> str:
    """
    用于 prompt 形状控制的“主角色”选择。

    优先级：admin > teacher > student。
    """
    if 'admin' in role_tags:
        return 'admin'
    if 'teacher' in role_tags:
        return 'teacher'
    return 'student'


def build_role_skill(role_tags: Set[str], allowed_tools: List[str]) -> str:
    """
    为模型构造“按角色区分的技能卡”。

    - skills 的作用：行为约束与工具选择指引（只使用查询/搜索类 GET 工具）。
    - 安全边界：始终由后端 policies + can_use_tool 二次校验强制兜底，skills 不能替代鉴权。
    """
    primary = _priority_role(role_tags)
    allowed = ', '.join(allowed_tools) if allowed_tools else '无'

    common = [
        '你当前只被允许使用“查询/搜索（get/列表）”类工具来获取事实。',
        f'当前后端允许的工具清单：{allowed}。',
        '当用户问「我有哪些权限/当前账号能做什么/我的角色与权限」时：一律优先调用 get_user_status，用返回中的 roles、permissions 回答；'
        '不要调用 list_permissions_catalog，除非你是管理员且用户明确要求「系统里全部权限点目录/权限字典」类全局清单（该工具仅管理员可用，未出现在你清单中则不可调用）。',
        '当用户问的是可通过工具检索到的事实（例如：我的状态/我的借用/待审批列表/设备列表/站内信/通知未读/系统健康）时：先调用匹配的工具，再用工具返回的数据回答。',
        '典型映射：问“借用记录/借了什么/什么时候借的/是否逾期/是否归还”→ get_my_borrow_records；问“借用申请进度/审批状态/我提交的申请”→ get_my_borrow_requests；'
        '问“站内信/消息列表/收件箱”→ query_messages；问“通知公告/铃铛消息”→ query_notifications；问“有多少条未读”→ count_unread_messages 或 count_unread_notifications。',
        '任何事实性结论必须来自工具返回；如果工具未提供足够信息，请明确说明信息不足并给出补充问题。',
        '最终面向用户的正文须为合法 Markdown：并列条目每行均以「- 」（横杠+空格）开头，禁止「-文字」粘连或仅首行带横杠。',
        '当用户提出写操作或需要变更业务数据的请求（例如：创建工单、推进流程、审批/拒绝/归还等写入动作）时：不要调用工具；说明当前阶段仅支持查询，请转人工或让具备权限的人操作。',
    ]

    if primary == 'admin':
        role_specific = [
            '管理员技能：除通用查询外，还可使用与后台 GET API 对齐的目录工具：'
            'search_users（搜用户）、list_students（学生列表）、list_teachers（教师全表）、'
            'list_roles / list_permissions_catalog（全库权限点目录，仅管理员；与普通用户问「我的权限」无关）、list_colleges（学院）、'
            'list_labs（实验室）、list_teacher_lab_links（教师-实验室关联）、'
            'query_borrow_requests（借用申请按视图规则过滤）、query_borrow_records（借用记录，需借用读权限）、'
            'list_maintenance_records（维护记录）、get_dashboard_statistics（仪表盘统计）。'
            '站内信与通知：query_messages、query_notifications、count_unread_messages、count_unread_notifications（与 /messages、/notifications 只读接口一致）。',
            '优先策略：查“老师/学生/账号”分别优先 list_teachers / list_students / search_users；'
            '全局借用申请与记录用 query_borrow_requests、query_borrow_records；'
            '系统健康仍走 get_system_health；待审批快捷列表可走 get_pending_borrow_requests；'
            '站内信相关优先 query_messages / count_unread_messages。',
        ]
    elif primary == 'teacher':
        role_specific = [
            '教师技能：可以查看待审批借用（get_pending_borrow_requests），但不提供系统健康（get_system_health）、不提供教师全表 list_teachers（该工具与 /teachers 一致仅管理员可用）。',
            '与后台 GET 一致的只读能力（若出现在工具清单中才可用）：'
            'search_users、list_students（可浏览学生数据范围与 /students 一致）、list_labs、query_borrow_requests（仅“分配给我”的申请）、'
            'query_borrow_records（需借用读权限时）、list_maintenance_records、get_dashboard_statistics、'
            'query_messages / query_notifications / count_unread_*（站内信与通知范围与视图一致，不得臆测他人私信内容）。',
            '优先策略：待审批列表走 get_pending_borrow_requests；我的借用/申请走 get_my_borrow_requests 或 get_my_borrow_records；'
            '未读或消息列表用 query_messages、query_notifications 及对应 count 工具。',
        ]
    else:
        role_specific = [
            '学生技能：只能查询“我的”相关信息（由后端按 user_management 各 ViewSet 过滤），不提供待审批列表、系统健康、教师全表或管理端专属目录。',
            '与后台 GET 一致的只读能力（若出现在清单中）：search_users（与 /users 一致）、list_students（仅本人档案）、'
            'list_labs、query_borrow_requests（仅本人申请）、list_maintenance_records、get_dashboard_statistics、'
            'query_messages / query_notifications / count_unread_*（站内信与通知范围与学生角色一致，管理员可见的全局消息不会出现）。',
            '优先策略：我的状态走 get_user_status；我的借用申请走 get_my_borrow_requests；我的借用记录走 get_my_borrow_records；'
            '设备列表走 list_accessible_devices；收件箱/通知用 query_messages、query_notifications。',
        ]

    return '\n'.join(common + role_specific)


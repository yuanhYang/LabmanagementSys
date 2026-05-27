from typing import Any, Callable, Dict

from .borrow import get_my_borrow_records, get_my_borrow_requests, get_pending_borrow_requests
from .devices import list_accessible_devices
from .directory import (
    get_dashboard_statistics,
    list_colleges,
    list_labs,
    list_maintenance_records,
    list_permissions_catalog,
    list_roles,
    list_students,
    list_teacher_lab_links,
    list_teachers,
    query_borrow_records,
    query_borrow_requests,
    search_users,
)
from .messages_query import (
    count_unread_messages,
    count_unread_notifications,
    query_messages,
    query_notifications,
)
from .system_health import get_system_health
from .user_status import get_user_status


def _get_user_status_adapter(*, user, **kwargs):
    return get_user_status(user)


def _get_system_health_adapter(*, user, **kwargs):
    return get_system_health()


def _get_my_borrow_requests_adapter(*, user, **kwargs):
    return get_my_borrow_requests(user=user, limit=int(kwargs.get('limit', 20)))


def _get_my_borrow_records_adapter(*, user, **kwargs):
    return get_my_borrow_records(user=user, limit=int(kwargs.get('limit', 20)))


def _get_pending_borrow_requests_adapter(*, user, **kwargs):
    return get_pending_borrow_requests(user=user, limit=int(kwargs.get('limit', 20)))


def _list_accessible_devices_adapter(*, user, **kwargs):
    return list_accessible_devices(
        user=user,
        limit=int(kwargs.get('limit', 20)),
        status=(kwargs.get('status') or '').strip(),
    )


def _search_users_adapter(*, user, **kwargs):
    return search_users(
        user,
        limit=int(kwargs.get('limit', 20)),
        search=str(kwargs.get('search', '') or ''),
        domain_id=str(kwargs.get('domain_id', '') or ''),
    )


def _list_students_adapter(*, user, **kwargs):
    return list_students(
        user,
        limit=int(kwargs.get('limit', 20)),
        student_id=str(kwargs.get('student_id', '') or ''),
        name=str(kwargs.get('name', '') or ''),
        class_no=str(kwargs.get('class_no', '') or ''),
    )


def _list_teachers_adapter(*, user, **kwargs):
    return list_teachers(
        user,
        limit=int(kwargs.get('limit', 20)),
        search=str(kwargs.get('search', '') or ''),
        status=str(kwargs.get('status', '') or ''),
    )


def _list_roles_adapter(*, user, **kwargs):
    return list_roles(user, limit=int(kwargs.get('limit', 50)))


def _list_permissions_catalog_adapter(*, user, **kwargs):
    return list_permissions_catalog(user, limit=int(kwargs.get('limit', 100)))


def _list_colleges_adapter(*, user, **kwargs):
    return list_colleges(
        user,
        limit=int(kwargs.get('limit', 50)),
        search=str(kwargs.get('search', '') or ''),
    )


def _list_labs_adapter(*, user, **kwargs):
    return list_labs(
        user,
        limit=int(kwargs.get('limit', 50)),
        search=str(kwargs.get('search', '') or ''),
    )


def _list_teacher_lab_links_adapter(*, user, **kwargs):
    tid = kwargs.get('teacher_id')
    lid = kwargs.get('lab_id')
    return list_teacher_lab_links(
        user,
        limit=int(kwargs.get('limit', 50)),
        teacher_id=int(tid) if tid is not None and tid != '' else None,
        lab_id=int(lid) if lid is not None and lid != '' else None,
    )


def _query_borrow_requests_adapter(*, user, **kwargs):
    return query_borrow_requests(
        user,
        limit=int(kwargs.get('limit', 20)),
        status=str(kwargs.get('status', '') or ''),
        search=str(kwargs.get('search', '') or ''),
    )


def _query_borrow_records_adapter(*, user, **kwargs):
    sp, dp = kwargs.get('student_pk'), kwargs.get('device_pk')
    return query_borrow_records(
        user,
        limit=int(kwargs.get('limit', 20)),
        status=str(kwargs.get('status', '') or ''),
        student_pk=int(sp) if sp is not None and sp != '' else None,
        device_pk=int(dp) if dp is not None and dp != '' else None,
        search=str(kwargs.get('search', '') or ''),
    )


def _list_maintenance_records_adapter(*, user, **kwargs):
    return list_maintenance_records(
        user,
        limit=int(kwargs.get('limit', 20)),
        device_id=str(kwargs.get('device_id', '') or ''),
        personnel=str(kwargs.get('personnel', '') or ''),
    )


def _get_dashboard_statistics_adapter(*, user, **kwargs):
    return get_dashboard_statistics(user)


def _query_messages_adapter(*, user, **kwargs):
    return query_messages(
        user,
        limit=int(kwargs.get('limit', 20)),
        scope=str(kwargs.get('scope', '') or ''),
        sent=str(kwargs.get('sent', '') or ''),
        message_type=str(kwargs.get('message_type', '') or ''),
        exclude_message_type=str(kwargs.get('exclude_message_type', '') or ''),
        status=str(kwargs.get('status', '') or ''),
    )


def _query_notifications_adapter(*, user, **kwargs):
    return query_notifications(
        user,
        limit=int(kwargs.get('limit', 20)),
        notification_type=str(kwargs.get('notification_type', '') or ''),
        scope=str(kwargs.get('scope', '') or ''),
        status=str(kwargs.get('status', '') or ''),
        search=str(kwargs.get('search', '') or ''),
    )


def _count_unread_messages_adapter(*, user, **kwargs):
    return count_unread_messages(user)


def _count_unread_notifications_adapter(*, user, **kwargs):
    return count_unread_notifications(user)


TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    'get_user_status': {
        'name': 'get_user_status',
        'description': '查询当前登录用户状态（非敏感字段）',
        'parameters_schema': {
            'type': 'object',
            'properties': {},
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'id': {'type': 'integer'},
                'user_id': {'type': 'string'},
                'username': {'type': 'string'},
                'name': {'type': 'string'},
                'email': {'type': 'string', 'description': '已脱敏邮箱'},
                'status': {'type': 'string'},
                'roles': {'type': 'array'},
                'permissions': {'type': 'array'},
            },
        },
        'executor': _get_user_status_adapter,
    },
    'get_system_health': {
        'name': 'get_system_health',
        'description': '查询系统健康状态摘要（数据库与Redis配置）',
        'parameters_schema': {
            'type': 'object',
            'properties': {},
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'service': {'type': 'string'},
                'db': {'type': 'object'},
                'redis_config': {'type': 'object'},
            },
        },
        'executor': _get_system_health_adapter,
    },
    'get_my_borrow_requests': {
        'name': 'get_my_borrow_requests',
        'description': '查询当前用户自己的借用申请列表（用于查看申请进度/审批状态）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {
                    'type': 'integer',
                    'minimum': 1,
                    'maximum': 100,
                    'default': 20,
                    'description': '返回条数上限',
                },
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'items': {'type': 'array', 'description': '借用申请白名单字段列表'},
                'count': {'type': 'integer'},
                'note': {'type': 'string'},
            },
        },
        'executor': _get_my_borrow_requests_adapter,
    },
    'get_my_borrow_records': {
        'name': 'get_my_borrow_records',
        'description': '查询当前用户自己的借用记录列表（用于判断是否已归还/是否逾期；字段包含 status/status_text/expected_return_date/return_date）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {
                    'type': 'integer',
                    'minimum': 1,
                    'maximum': 100,
                    'default': 20,
                    'description': '返回条数上限',
                },
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'items': {'type': 'array', 'description': '借用记录白名单字段列表'},
                'count': {'type': 'integer'},
                'note': {'type': 'string'},
            },
        },
        'executor': _get_my_borrow_records_adapter,
    },
    'get_pending_borrow_requests': {
        'name': 'get_pending_borrow_requests',
        'description': '查询待审批借用申请（教师/管理员）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {
                    'type': 'integer',
                    'minimum': 1,
                    'maximum': 100,
                    'default': 20,
                    'description': '返回条数上限',
                },
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'items': {'type': 'array', 'description': '待审批申请白名单字段列表'},
                'count': {'type': 'integer'},
            },
        },
        'executor': _get_pending_borrow_requests_adapter,
    },
    'list_accessible_devices': {
        'name': 'list_accessible_devices',
        'description': '查询当前用户可访问范围内的设备列表',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {
                    'type': 'integer',
                    'minimum': 1,
                    'maximum': 100,
                    'default': 20,
                    'description': '返回条数上限',
                },
                'status': {
                    'type': 'string',
                    'enum': ['available', 'borrowed', 'maintenance', 'damaged', 'retired'],
                    'description': '按设备状态过滤，可不传',
                },
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {
            'type': 'object',
            'properties': {
                'items': {'type': 'array', 'description': '设备白名单字段列表'},
                'count': {'type': 'integer'},
            },
        },
        'executor': _list_accessible_devices_adapter,
    },
    'search_users': {
        'name': 'search_users',
        'description': '搜索用户列表（与 /users 列表语义一致；有 search 时最多 20 条）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'search': {'type': 'string', 'description': '按姓名/用户名/学号工号等模糊搜'},
                'domain_id': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object', 'properties': {'items': {'type': 'array'}, 'count': {'type': 'integer'}}},
        'executor': _search_users_adapter,
    },
    'list_students': {
        'name': 'list_students',
        'description': '查询学生（与 /students 数据范围一致；非教师/管理员仅能看本人）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'student_id': {'type': 'string'},
                'name': {'type': 'string'},
                'class_no': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object', 'properties': {'items': {'type': 'array'}, 'count': {'type': 'integer'}}},
        'executor': _list_students_adapter,
    },
    'list_teachers': {
        'name': 'list_teachers',
        'description': '查询教师全表（仅管理员，与 /teachers 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'search': {'type': 'string'},
                'status': {'type': 'string', 'description': 'normal/frozen/banned 等'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object', 'properties': {'items': {'type': 'array'}, 'count': {'type': 'integer'}}},
        'executor': _list_teachers_adapter,
    },
    'list_roles': {
        'name': 'list_roles',
        'description': '查询系统角色列表（仅管理员，与 /roles 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 200, 'default': 50}},
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_roles_adapter,
    },
    'list_permissions_catalog': {
        'name': 'list_permissions_catalog',
        'description': '查询系统内全部权限点目录（仅管理员，与 /permissions 一致）。用户若只问「我有哪些权限」应使用 get_user_status。',
        'parameters_schema': {
            'type': 'object',
            'properties': {'limit': {'type': 'integer', 'minimum': 1, 'maximum': 500, 'default': 100}},
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_permissions_catalog_adapter,
    },
    'list_colleges': {
        'name': 'list_colleges',
        'description': '查询学院列表（仅管理员，与 /colleges 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 50},
                'search': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_colleges_adapter,
    },
    'list_labs': {
        'name': 'list_labs',
        'description': '查询实验室列表（与 /labs 只读列表一致，登录即可）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 50},
                'search': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_labs_adapter,
    },
    'list_teacher_lab_links': {
        'name': 'list_teacher_lab_links',
        'description': '查询教师-实验室关联（仅管理员，与 /teacher-lab-associations 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 50},
                'teacher_id': {'type': 'integer', 'description': 'Teacher 主键 id'},
                'lab_id': {'type': 'integer', 'description': 'Lab 主键 lab_id'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_teacher_lab_links_adapter,
    },
    'query_borrow_requests': {
        'name': 'query_borrow_requests',
        'description': '查询借用申请（与 /borrow-requests 列表范围一致；管理员全量、教师/学生按规则收缩）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'status': {'type': 'string'},
                'search': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _query_borrow_requests_adapter,
    },
    'query_borrow_records': {
        'name': 'query_borrow_records',
        'description': '查询借用记录（与 /borrow-records 一致；需借用读权限 BorrowPermission）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'status': {'type': 'string'},
                'student_pk': {'type': 'integer', 'description': '学生表主键 id'},
                'device_pk': {'type': 'integer', 'description': '设备主键 device_id'},
                'search': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _query_borrow_records_adapter,
    },
    'list_maintenance_records': {
        'name': 'list_maintenance_records',
        'description': '查询设备维护记录（与 /maintenance-records GET 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'device_id': {'type': 'string'},
                'personnel': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _list_maintenance_records_adapter,
    },
    'get_dashboard_statistics': {
        'name': 'get_dashboard_statistics',
        'description': '获取统计面板指标（与 /statistics/dashboard/ 一致）',
        'parameters_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False},
        'return_schema': {'type': 'object'},
        'executor': _get_dashboard_statistics_adapter,
    },
    'query_messages': {
        'name': 'query_messages',
        'description': '查询站内信/消息列表（与 GET /messages/ 的 get_queryset 范围一致，含个人信与可见通知）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'scope': {'type': 'string', 'description': 'individual | all | students | teachers | admins'},
                'sent': {'type': 'string', 'description': 'true / false，是否只看已发/已收'},
                'message_type': {'type': 'string'},
                'exclude_message_type': {'type': 'string'},
                'status': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _query_messages_adapter,
    },
    'query_notifications': {
        'name': 'query_notifications',
        'description': '查询通知列表（与 GET /notifications/ 一致）',
        'parameters_schema': {
            'type': 'object',
            'properties': {
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': 100, 'default': 20},
                'notification_type': {'type': 'string', 'description': 'system|reminder|announcement|maintenance'},
                'scope': {'type': 'string'},
                'status': {'type': 'string'},
                'search': {'type': 'string'},
            },
            'required': [],
            'additionalProperties': False,
        },
        'return_schema': {'type': 'object'},
        'executor': _query_notifications_adapter,
    },
    'count_unread_messages': {
        'name': 'count_unread_messages',
        'description': '站内信未读数（与 GET /messages/unread_count/ 一致）',
        'parameters_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False},
        'return_schema': {'type': 'object', 'properties': {'unread_count': {'type': 'integer'}}},
        'executor': _count_unread_messages_adapter,
    },
    'count_unread_notifications': {
        'name': 'count_unread_notifications',
        'description': '通知未读数（与 GET /notifications/unread_count/ 一致）',
        'parameters_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False},
        'return_schema': {'type': 'object', 'properties': {'unread_count': {'type': 'integer'}}},
        'executor': _count_unread_notifications_adapter,
    },
}


def list_tool_names():
    return list(TOOL_REGISTRY.keys())


def list_tool_schemas():
    return [
        {
            'name': tool['name'],
            'description': tool['description'],
            'parameters': tool.get('parameters_schema', {}),
            'returns': tool.get('return_schema', {}),
        }
        for tool in TOOL_REGISTRY.values()
    ]


def get_tool(tool_name: str) -> Dict[str, Any]:
    tool = TOOL_REGISTRY.get(tool_name)
    if not tool:
        raise ValueError(f'未知工具: {tool_name}')
    return tool


def execute_tool(tool_name: str, *, user, args=None):
    args = args or {}
    tool = get_tool(tool_name)
    executor: Callable = tool['executor']
    return executor(user=user, **args)

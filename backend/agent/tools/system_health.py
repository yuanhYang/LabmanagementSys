from typing import Any, Dict

from django.conf import settings
from django.db import connection


def get_system_health() -> Dict[str, Any]:
    """
    返回给 Agent 使用的轻量健康快照。
    """
    db_ok = True
    db_error = None
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception as exc:  # pragma: no cover
        db_ok = False
        db_error = str(exc)

    redis_conf = {
        'host': getattr(settings, 'REDIS_HOST', ''),
        'port': getattr(settings, 'REDIS_PORT', ''),
    }

    return {
        'service': 'TEST_LAB Backend',
        'db': {'ok': db_ok, 'error': db_error},
        'redis_config': redis_conf,
    }
